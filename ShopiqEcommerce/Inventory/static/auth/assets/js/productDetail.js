    const sizesByColor = JSON.parse(document.getElementById('sizes-data').textContent);
    const prices = JSON.parse(document.getElementById('price-data').textContent);
    const sizeOptionsContainer = document.getElementById('size-options');
    const priceDisplay = document.getElementById('dynamic-price');

    // Updates the price based on selected color and size
    function updatePrice() {
        const selectedColor = document.querySelector('input[name="color"]:checked');
        const selectedSize = document.querySelector('input[name="size"]:checked');

        if (selectedColor && selectedSize) {
            const key = `${selectedColor.value}_${selectedSize.value}`;
            const price = prices[key];
            if (price !== undefined) {
                priceDisplay.textContent = `₹${parseFloat(price).toFixed(2)}`;
            } else {
                priceDisplay.textContent = '₹N/A';
            }
        }
    }

    //   Renders sizes for selected color and auto-selects first size
    function showSizes(colorId) {
        const sizes = sizesByColor[colorId];
        sizeOptionsContainer.innerHTML = '';

        if (sizes && sizes.length > 0) {
            sizes.forEach((size, index) => {
                const inputId = `size-${colorId}-${size.id}`;
                const li = document.createElement('li');
                li.className = 'variant__size--list';
                li.innerHTML = `
                    <input id="${inputId}" name="size" type="radio" value="${size.id}" class="size-radio" ${index === 0 ? 'checked' : ''}>
                    <label class="variant__size--value" for="${inputId}">${size.name.toUpperCase()}</label>
                `;
                sizeOptionsContainer.appendChild(li);
            });

            // Bind change event to all size inputs
            document.querySelectorAll('.size-radio').forEach(input => {
                input.addEventListener('change', updatePrice);
            });

            // Immediately update price for the first size
            updatePrice();
        } else {
            sizeOptionsContainer.innerHTML = '<li class="text-danger">No sizes available</li>';
            priceDisplay.textContent = '₹N/A';
        }
    }

    //  Quantity buttons
    document.addEventListener("DOMContentLoaded", function () {
        const firstColor = document.querySelector('.variant__color--list input:checked');
        if (firstColor) {
            showSizes(firstColor.value);
        }

        // Color change event
        document.querySelectorAll('input[name="color"]').forEach(input => {
            input.addEventListener('change', function () {
                showSizes(this.value);
            });
        });

        // Add to cart form submission
        var form = document.getElementById('add-to-cart-form');
        form.addEventListener('submit', function (e) {
            var selectedColor = document.querySelector('input[name="color"]:checked');
            var selectedSize = document.querySelector('input[name="size"]:checked');

            if (!selectedColor || !selectedSize) {
                e.preventDefault();
                alert("Please select both color and size before adding to cart.");
                return;
            }
            document.getElementById('selected-color').value = selectedColor.value;
            document.getElementById('selected-size').value = selectedSize.value;

        });
        
        var wishlistForm = document.getElementById('wishlist-form');
        wishlistForm.addEventListener('submit', function (e) {
            var selectedColor = document.querySelector('input[name="color"]:checked');
            var selectedSize = document.querySelector('input[name="size"]:checked');
            var quantity = document.getElementById('quantity-input')

            if (!selectedColor || !selectedSize) {
                e.preventDefault();
                alert("Please select both color and size before adding to cart.");
                return;
            }
            alert('quantity'+quantity)
            document.getElementById('wishlist-color').value = selectedColor.value;
            document.getElementById('wishlist-size').value = selectedSize.value;
            document.getElementById("wishlist-quantity").value = quantity.value;

        });
    });


document.addEventListener('DOMContentLoaded', function () {
    const stars = document.querySelectorAll('#star-rating .rating__list');
    const ratingInput = document.getElementById('rating-value');

    stars.forEach((star, index) => {
        star.addEventListener('click', () => {
            const rating = parseInt(star.getAttribute('data-value'));
            ratingInput.value = rating;

            stars.forEach((s, i) => {
                const filled = s.querySelector('.filled-star');
                const unfilled = s.querySelector('.unfilled-star');

                if (i < rating) {
                    filled.classList.remove('d-none');
                    unfilled.classList.add('d-none');
                } else {
                    filled.classList.add('d-none');
                    unfilled.classList.remove('d-none');
                }
            });
        });
    });
});