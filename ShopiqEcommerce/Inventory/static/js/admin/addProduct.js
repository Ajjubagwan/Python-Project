  let rowIndex = 1;

  function addProductImageRow() {
    const container = document.getElementById('image-rows');

    const rowHTML = `
      <div class="row image-row" id="row-${rowIndex}">
        <div class="col-md-3">
          <div class="form-group">
            <label for="colorImage${rowIndex}">Color Image</label>
            <div class="input-group">
              <div class="custom-file">
                <input type="file" class="custom-file-input" id="colorImage${rowIndex}" name="color_image[]">
                <label class="custom-file-label">Choose file</label>
              </div>
              <div class="input-group-append">
                <span class="input-group-text">Upload</span>
              </div>
            </div>
          </div>
        </div>

        <div class="col-md-3">
          <div class="form-group">
            <label>Image color:</label>
            <input list="custom-options" name="image_color[]" class="form-control" />
          </div>
        </div>

        <div class="col-md-3">
          <div class="form-group">
            <label>Main Image:</label>
            <div class="form-group clearfix">
              <div class="icheck-primary d-inline">
                <input type="checkbox" name="is_main_image[]">
                <label>Use as main image</label>
              </div>
            </div>
          </div>
        </div>

        <div class="col-md-3 d-flex align-items-end">
          <div class="form-group w-100">
            <label class="d-block">Action:</label>
            <button type="button" class="btn btn-outline-danger btn-sm w-100" onclick="removeRow('row-${rowIndex}')">Delete</button>
          </div>
        </div>
      </div>
    `;

    container.insertAdjacentHTML('beforeend', rowHTML);
    rowIndex++;
  }

  function removeRow(id) {
    const row = document.getElementById(id);
    if (row) row.remove();
  }

// Add Product variation row

  let variantRowIndex = 1;

  function addVariantRow() {
    const container = document.getElementById('variant-rows');

    const rowHTML = `
      <div class="row variant-row mb-3" id="variant-row-${variantRowIndex}">
        <div class="col-md-3">
          <div class="form-group">
            <label>Product Size:</label>
            <input list="size-options" name="product_size[]" class="form-control" />
          </div>
        </div>

        <div class="col-md-3">
          <div class="form-group">
            <label>Color:</label>
            <input list="color-options" name="product_color[]" class="form-control" />
          </div>
        </div>

        <div class="col-md-3">
          <div class="form-group">
            <label>Stock/Available Quantity:</label>
            <input type="text" name="quantity[]" class="form-control" placeholder="Enter quantity">
          </div>
        </div>

        <div class="col-md-2">
          <div class="form-group">
            <label>Price:</label>
            <input type="text" name="price[]" class="form-control" placeholder="Enter price">
          </div>
        </div>

        <div class="col-md-1 d-flex align-items-end">
          <button type="button" class="btn btn-danger btn-sm" onclick="removeVariantRow('variant-row-${variantRowIndex}')">Delete</button>
        </div>
      </div>
    `;

    container.insertAdjacentHTML('beforeend', rowHTML);
    variantRowIndex++;
  }

  function removeVariantRow(id) {
    const row = document.getElementById(id);
    if (row) row.remove();
  }

  



  // Function to add new main section
function getMainSectionHTML() {
  return `
    <div class="main-section">
      <div class="form-group">
        <label>Main Section Heading:</label>
        <input type="text" class="form-control main-heading" name="main_heading[]" placeholder="Enter main section heading">
      </div>
      <div class="sub-section">
        ${getSubRowHTML()}
      </div>
      <button type="button" class="btn btn-outline-success btn-sm add-sub-row">+ Add Subheading</button>
      <hr>
    </div>
  `;
}

function getSubRowHTML() {
  return `
    <div class="form-row d-flex align-items-end mb-2">
      <div class="col">
        <label>Subheading:</label>
        <input type="text" name="sub_key[]" class="form-control sub-key" placeholder="Subheading key">
      </div>
      <div class="col">
        <label>Value:</label>
        <input type="text" name="sub_value[]" class="form-control sub-value" placeholder="Value">
      </div>
      <div class="col-auto">
        <button type="button" class="btn btn-danger btn-sm remove-sub-row">Remove</button>
      </div>
    </div>
  `;
}


  // Add new main section
  document.getElementById("add-main-section").addEventListener("click", function () {
    document.getElementById("specification-container").insertAdjacentHTML("beforeend", getMainSectionHTML());
  });

  // Event delegation to add and remove sub-rows dynamically
  document.getElementById("specification-container").addEventListener("click", function (e) {
    if (e.target.classList.contains("add-sub-row")) {
      const subSection = e.target.previousElementSibling;
      subSection.insertAdjacentHTML("beforeend", getSubRowHTML());
    }
    if (e.target.classList.contains("remove-sub-row")) {
      const row = e.target.closest(".form-row");
      row.remove();
    }
  });


  function toggleSpecSection() {
    var value = document.getElementById("product-type").value;

    // Hide all
    document.getElementById("clothing-details-section").style.display = "none";
    document.getElementById("electronics-details-section").style.display = "none";
    document.getElementById("medicine-details-section").style.display = "none";
    document.getElementById("product-specification-section").style.display = "none";

    // Show only the selected section
    if (value === "clothing") {
      document.getElementById("clothing-details-section").style.display = "block";
      document.getElementById("product-specification-section").style.display = "block";
    } else if (value === "electronics") {
      document.getElementById("electronics-details-section").style.display = "block";
      document.getElementById("product-specification-section").style.display = "block";
    } else if (value === "medicine") {
      document.getElementById("medicine-details-section").style.display = "block";
      document.getElementById("product-specification-section").style.display = "block";
    }
  }

function getSubcategories(){
    alert('jai shri Ram')
    var main_category = document.getElementById("main-category").value;
    var url = document.getElementById("main-category").getAttribute("data-url");
      $.ajax({
      url: url,
      data: {
        parent_id: main_category
      },
      success: function(response) {
        var subSelect = $('#sub-category');
        subSelect.empty(); // Clear old options

        response.subcategories.forEach(function(sub) {
          subSelect.append(`<option value="${sub.id}">${sub.name}</option>`);
        });

        subSelect.trigger('change'); // Required for select2
      }
    });

}

