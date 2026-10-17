/**
 * DeepShield AI - Theme & Navigation Enhancements
 */

document.addEventListener("DOMContentLoaded", () => {
  // Highlight active navigation link
  const currentPath = window.location.pathname;
  const navLinks = document.querySelectorAll(".nav-link");

  navLinks.forEach((link) => {
    const href = link.getAttribute("href");
    if (
      href === currentPath ||
      (currentPath === "/" && (href === "/" || href === "/index.html")) ||
      (currentPath.includes(href) && href !== "/")
    ) {
      link.classList.add("active");
    } else {
      link.classList.remove("active");
    }
  });

  // Header scroll blur effect
  const header = document.querySelector(".header-nav");
  if (header) {
    window.addEventListener("scroll", () => {
      if (window.scrollY > 20) {
        header.style.boxShadow = "0 10px 30px rgba(0, 0, 0, 0.4)";
      } else {
        header.style.boxShadow = "none";
      }
    });
  }
});
