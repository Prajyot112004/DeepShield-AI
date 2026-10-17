import io
from typing import Tuple, Optional
import numpy as np
import torch
import torch.nn as nn
import cv2
from PIL import Image
from backend.models.preprocessing import preprocess_image
from backend.models.xception_loader import get_xception_model, get_xception_target_layer, get_device
from backend.models.resnet_loader import get_resnet_model, get_resnet_target_layer


class GradCAM:
    def __init__(self, model: nn.Module, target_layer: nn.Module):
        self.model = model
        self.target_layer = target_layer
        self.activations = []
        self.gradients = []
        self.handles = []
        self._register_hooks()

    def _register_hooks(self):
        def forward_hook(module, input, output):
            self.activations.append(output)

        def backward_hook(module, grad_in, grad_out):
            self.gradients.append(grad_out[0])

        self.handles.append(self.target_layer.register_forward_hook(forward_hook))
        self.handles.append(self.target_layer.register_full_backward_hook(backward_hook))

    def remove_hooks(self):
        for h in self.handles:
            h.remove()
        self.handles = []

    def generate(self, input_tensor: torch.Tensor) -> np.ndarray:
        """
        Executes Grad-CAM for binary classification output (single logit).
        Returns: 2D numpy array normalized between 0.0 and 1.0.
        """
        self.activations.clear()
        self.gradients.clear()

        # Requires grad on input or internal layers
        input_tensor = input_tensor.clone().detach().requires_grad_(True)
        self.model.zero_grad()

        # Forward pass (need grad enabled)
        with torch.enable_grad():
            output = self.model(input_tensor)
            # Backward pass on the single logit
            output.backward(gradient=torch.ones_like(output))

        if not self.activations or not self.gradients:
            raise RuntimeError("Grad-CAM hooks failed to capture activations or gradients.")

        # activations: [1, C, H, W], gradients: [1, C, H, W]
        act = self.activations[0].detach().cpu().numpy()[0]
        grad = self.gradients[0].detach().cpu().numpy()[0]

        # Global average pooling of gradients: weights shape [C]
        weights = np.mean(grad, axis=(1, 2))

        # Weighted combination: sum_k (alpha_k * A^k)
        cam = np.zeros(act.shape[1:], dtype=np.float32)
        for i, w in enumerate(weights):
            cam += w * act[i]

        # Apply ReLU
        cam = np.maximum(cam, 0)

        # Normalize
        cam_min, cam_max = np.min(cam), np.max(cam)
        if cam_max > cam_min:
            cam = (cam - cam_min) / (cam_max - cam_min)
        else:
            cam = np.zeros_like(cam)

        return cam


def create_gradcam_visual(
    image_bytes: bytes,
    model_choice: str = "xception"
) -> bytes:
    """
    Generates a 3-panel visualization:
    [Original Image | Grad-CAM Heatmap | Explanatory Overlay]
    Returns PNG image bytes.
    """
    device = get_device()
    input_tensor = preprocess_image(image_bytes).to(device)

    # Load requested model and layer
    if model_choice.lower() == "resnet":
        model = get_resnet_model()
        target_layer = get_resnet_target_layer(model)
        model_title = "ResNet-18"
    else:
        model = get_xception_model()
        target_layer = get_xception_target_layer(model)
        model_title = "XceptionNet"

    # Temporarily enable grads on target layer & params
    orig_grad_states = []
    for param in model.parameters():
        orig_grad_states.append(param.requires_grad)
        param.requires_grad = True

    grad_cam = GradCAM(model, target_layer)
    try:
        heatmap_norm = grad_cam.generate(input_tensor)
    finally:
        grad_cam.remove_hooks()
        # Restore grad states
        for param, state in zip(model.parameters(), orig_grad_states):
            param.requires_grad = state

    # Load original image for visualization
    pil_orig = Image.open(io.BytesIO(image_bytes)).convert("RGB")
    orig_np = np.array(pil_orig)
    orig_h, orig_w = orig_np.shape[:2]

    # Resize original to square 360x360 for clean composite display
    display_size = (360, 360)
    img_resized = cv2.resize(orig_np, display_size, interpolation=cv2.INTER_AREA)

    # Resize heatmap to match display size
    heatmap_resized = cv2.resize(heatmap_norm, display_size, interpolation=cv2.INTER_LINEAR)
    heatmap_uint8 = np.uint8(255 * heatmap_resized)

    # Apply Jet color map
    heatmap_color = cv2.applyColorMap(heatmap_uint8, cv2.COLORMAP_JET)
    heatmap_color_rgb = cv2.cvtColor(heatmap_color, cv2.COLOR_BGR2RGB)

    # Overlay (0.6 original + 0.4 heatmap)
    overlay = cv2.addWeighted(img_resized, 0.65, heatmap_color_rgb, 0.35, 0)

    # Create composite 3-panel canvas
    gap = 12
    banner_height = 42
    total_w = display_size[0] * 3 + gap * 2
    total_h = display_size[1] + banner_height

    canvas = np.full((total_h, total_w, 3), 15, dtype=np.uint8)  # dark background

    # Panels placement
    canvas[banner_height:, :display_size[0]] = img_resized
    canvas[banner_height:, display_size[0] + gap : display_size[0] * 2 + gap] = heatmap_color_rgb
    canvas[banner_height:, (display_size[0] + gap) * 2 :] = overlay

    # Add text labels on top banner
    font = cv2.FONT_HERSHEY_SIMPLEX
    labels = [
        ("Original Input", 10),
        (f"{model_title} Attention Heatmap", display_size[0] + gap + 10),
        ("Explanatory Overlay", (display_size[0] + gap) * 2 + 10)
    ]
    for text, x_pos in labels:
        cv2.putText(canvas, text, (x_pos, 28), font, 0.62, (230, 235, 255), 1, cv2.LINE_AA)

    # Encode to PNG
    success, encoded_img = cv2.imencode(".png", cv2.cvtColor(canvas, cv2.COLOR_RGB2BGR))
    if not success:
        raise RuntimeError("Failed to encode Grad-CAM composite image to PNG.")

    return encoded_img.tobytes()
