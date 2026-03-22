// Add small browser-side enhancements for the UI.
document.addEventListener('DOMContentLoaded', () => {
    const deleteButtons = document.querySelectorAll('.delete-button');

    deleteButtons.forEach((button) => {
        button.addEventListener('click', (event) => {
            const shouldDelete = window.confirm('Are you sure you want to delete this provider?');
            if (!shouldDelete) {
                event.preventDefault();
            }
        });
    });
});
