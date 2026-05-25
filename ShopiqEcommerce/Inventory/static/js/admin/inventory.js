function getProductVariations(selectElement) {
    const productId = selectElement.value;
    const url = selectElement.dataset.url;

    if (!productId) return;

    fetch(`${url}?product_id=${productId}`)
        .then(response => response.json())
        .then(data => {
            const tbody = selectElement.closest('.product-card').querySelector('.variation-table-body');
            tbody.innerHTML = "";

            if (data.variations.length === 0) {
                tbody.innerHTML = `<tr><td colspan="7">No variations found</td></tr>`;
                return;
            }

            data.variations.forEach((variation, index) => {
                const row = document.createElement("tr");
                row.innerHTML = `
                    <td>${index + 1}</td>
                    <td>${variation.size || '-'}</td>
                    <td>${variation.color || '-'}</td>
                    <td>${variation.stock}</td>
                    <td>${variation.price}</td>
                    <td>
                        <input type="number" name="quantity_${variation.id}" min="1" max="${variation.stock}" class="form-control" style="width: 80px;" />
                    </td>
                    <td>
                        <input type="checkbox" name="product[${productId}][variation_selected][]" value="${variation.id}" />
                    </td>
                `;
                tbody.appendChild(row);
            });
        })
        .catch(error => {
            console.error("Error fetching variations:", error);
        });
}


function validateForm() {
    // Get all checkboxes for variations
    const variationCheckboxes = document.querySelectorAll('input[type="checkbox"][name^="product"][name$="[variation_selected][]"]');
    
    let isAnyVariationSelected = false;

    variationCheckboxes.forEach(checkbox => {
        if (checkbox.checked) {
            isAnyVariationSelected = true;
        }
    });

    if (!isAnyVariationSelected) {
        alert("Please select at least one product and variation before submitting.");
        return false; // Prevent form submission
    }

    return true; // Allow submission
}