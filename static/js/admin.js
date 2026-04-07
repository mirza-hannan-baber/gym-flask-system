// Toggle sidebar
document.querySelector('.sidebar-toggle').addEventListener('click', () => {
    document.querySelector('.admin-sidebar').classList.toggle('collapsed');
});

// Close button
document.querySelector(".close-btn").addEventListener("click", () => {
    document.querySelector(".admin-sidebar").style.display = "none";
    document.querySelector(".main-content").style.width = "100%";
});