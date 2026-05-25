function updateQuantity(cartId, action) {
    if (!cartId || isNaN(cartId)) {
        alert("Invalid cart ID");
        return;
    }

    fetch(window.CART_UPDATE_URL, {
        method: "POST",
        headers: {
            "Content-Type": "application/x-www-form-urlencoded",
            "X-CSRFToken": window.CSRF_TOKEN
        },
        body: `cart_id=${cartId}&action=${action}`
    })
    .then(response => response.json())
    .then(data => {
        if (data.success) {
            const row = document.querySelector(`tr[data-cart-id='${cartId}']`);
            if (row) {
                const qtyInput = row.querySelector(".quantity__number");
                const totalPrice = row.querySelector(".cart__price.end");

                if (qtyInput) qtyInput.value = data.quantity;
                if (totalPrice) totalPrice.textContent = "₹" + data.total_price.toFixed(2);
            }
        } else {
            alert(data.error || "Failed to update cart.");
        }
    })
    .catch(err => {
        console.error("Error updating cart:", err);
        alert("Something went wrong.");
    });
}
