// Simple form validation
document.addEventListener('DOMContentLoaded', function () {
    const forms = document.querySelectorAll('form');
    forms.forEach(form => {
        form.addEventListener('submit', function (e) {
            const required = form.querySelectorAll('[required]');
            let isValid = true;
            required.forEach(input => {
                if (!input.value.trim()) {
                    alert('Please fill in all required fields.');
                    isValid = false;
                }
            });
            if (!isValid) {
                e.preventDefault();
            }
        });
    });
});

// Example: Dynamic product filtering (simplified)
function filterProducts(grade) {
    const products = document.querySelectorAll('.product-card');
    products.forEach(product => {
        if (grade === 'all' || product.dataset.grade === grade) {
            product.style.display = 'block';
        } else {
            product.style.display = 'none';
        }
    });
}
// Add any dynamic behavior here
document.addEventListener('DOMContentLoaded', function () {
    console.log('FarmCart loaded!');
});
