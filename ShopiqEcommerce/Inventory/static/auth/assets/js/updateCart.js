    // document.addEventListener("DOMContentLoaded", function () {
    //     document.querySelectorAll(".quantity__value").forEach(function (button) {
    //         button.addEventListener("click", function () {
    //             const cartId = this.getAttribute("data-id");
    //             const action = this.classList.contains("increase") ? "increase" : "decrease";

    //             fetch("{% url 'update_cart_quantity' %}", {
    //                 method: "POST",
    //                 headers: {
    //                     "Content-Type": "application/x-www-form-urlencoded",
    //                     "X-CSRFToken": "{{ csrf_token }}"
    //                 },
    //                 body: `cart_id=${cartId}&action=${action}`
    //             })
    //             .then(res => res.json())
    //             .then(data => {
    //                 if (data.success) {
    //                     const itemRow = document.querySelector(`[data-cart-id='${cartId}']`);
    //                     itemRow.querySelector(".quantity__number").value = data.quantity;
    //                     itemRow.querySelector(".price-amount").textContent = `₹${data.total_price.toFixed(2)}`;

    //                     // Optionally update subtotal and total
    //                     if (data.subtotal !== undefined && data.total !== undefined) {
    //                         document.getElementById("mini-subtotal").textContent = `₹${data.subtotal.toFixed(2)}`;
    //                         document.getElementById("mini-total").textContent = `₹${data.total.toFixed(2)}`;
    //                     }
    //                 } else {
    //                     alert(data.error || "Failed to update cart.");
    //                 }
    //             });
    //         });
    //     });
    // });


document.addEventListener("DOMContentLoaded", function () {
    document.querySelectorAll(".quantity__value").forEach(function (button) {
        button.addEventListener("click", function () {
            const cartId = this.getAttribute("data-id");
            const action = this.classList.contains("increase") ? "increase" : "decrease";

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
            .then(res => res.json())
            .then(data => {
                if (data.success) {
                    const itemRow = document.querySelector(`[data-cart-id='${cartId}']`);
                    itemRow.querySelector(".quantity__number").value = data.quantity;
                    itemRow.querySelector(".price-amount").textContent = `₹${data.total_price.toFixed(2)}`;

                    // Optionally update subtotal and total
                    if (data.subtotal !== undefined && data.total !== undefined) {
                        const subtotalElem = document.getElementById("mini-subtotal");
                        const totalElem = document.getElementById("mini-total");
                        if (subtotalElem) subtotalElem.textContent = `₹${data.subtotal.toFixed(2)}`;
                        if (totalElem) totalElem.textContent = `₹${data.total.toFixed(2)}`;
                    }
                } else {
                    alert(data.error || "Failed to update cart.");
                }
            })
            .catch(err => {
                console.error("Error updating cart:", err);
                alert("Something went wrong.");
            });
        });
    });
});
