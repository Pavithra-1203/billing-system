// Modern Billing System JavaScript Module

document.addEventListener('DOMContentLoaded', () => {
  initModals();
  initInvoiceBuilder();
  initPaymentForms();
  initEntityForms();
});

// ============================================================================
// Toast Notifications
// ============================================================================
function showToast(message, type = 'success') {
  let container = document.querySelector('.toast-container');
  if (!container) {
    container = document.createElement('div');
    container.className = 'toast-container';
    document.body.appendChild(container);
  }

  const toast = document.createElement('div');
  toast.className = `toast toast-${type}`;
  toast.innerHTML = `
    <span>${type === 'success' ? '✓' : '⚠'}</span>
    <div>${message}</div>
  `;
  container.appendChild(toast);

  setTimeout(() => {
    toast.style.opacity = '0';
    toast.style.transform = 'translateY(10px)';
    toast.style.transition = 'all 0.3s ease';
    setTimeout(() => toast.remove(), 300);
  }, 4000);
}

// ============================================================================
// Modal System
// ============================================================================
function initModals() {
  // Open modal buttons
  document.querySelectorAll('[data-modal-target]').forEach(btn => {
    btn.addEventListener('click', (e) => {
      e.preventDefault();
      const targetId = btn.getAttribute('data-modal-target');
      const modal = document.getElementById(targetId);
      if (modal) modal.classList.add('open');
    });
  });

  // Close buttons
  document.querySelectorAll('[data-modal-close], .close-btn').forEach(btn => {
    btn.addEventListener('click', () => {
      const modal = btn.closest('.modal-overlay');
      if (modal) modal.classList.remove('open');
    });
  });

  // Close on outside click
  window.addEventListener('click', (e) => {
    if (e.target.classList.contains('modal-overlay')) {
      e.target.classList.remove('open');
    }
  });
}

// ============================================================================
// Invoice Builder Logic
// ============================================================================
function initInvoiceBuilder() {
  const itemsContainer = document.getElementById('invoice-items-body');
  const addItemBtn = document.getElementById('add-item-btn');
  const discountInput = document.getElementById('discount-amount-input');
  
  if (!itemsContainer || !addItemBtn) return;

  function recalculateTotals() {
    let subtotal = 0;
    let totalTax = 0;

    const rows = itemsContainer.querySelectorAll('.invoice-item-row');
    rows.forEach(row => {
      const qty = parseFloat(row.querySelector('.item-qty').value) || 0;
      const price = parseFloat(row.querySelector('.item-price').value) || 0;
      const taxRate = parseFloat(row.querySelector('.item-tax').value) || 0;

      const itemSubtotal = qty * price;
      const itemTax = itemSubtotal * (taxRate / 100);
      const itemTotal = itemSubtotal + itemTax;

      row.querySelector('.item-total-display').textContent = itemTotal.toFixed(2);
      subtotal += itemSubtotal;
      totalTax += itemTax;
    });

    const discount = parseFloat(discountInput ? discountInput.value : 0) || 0;
    const grandTotal = Math.max(0, subtotal + totalTax - discount);

    const subtotalEl = document.getElementById('summary-subtotal');
    const taxEl = document.getElementById('summary-tax');
    const totalEl = document.getElementById('summary-total');

    if (subtotalEl) subtotalEl.textContent = subtotal.toFixed(2);
    if (taxEl) taxEl.textContent = totalTax.toFixed(2);
    if (totalEl) totalEl.textContent = grandTotal.toFixed(2);
  }

  function bindRowEvents(row) {
    const productSelect = row.querySelector('.product-select');
    if (productSelect) {
      productSelect.addEventListener('change', () => {
        const option = productSelect.options[productSelect.selectedIndex];
        if (option && option.value) {
          const price = option.getAttribute('data-price');
          const tax = option.getAttribute('data-tax');
          const name = option.getAttribute('data-name');
          if (price) row.querySelector('.item-price').value = price;
          if (tax) row.querySelector('.item-tax').value = tax;
          if (name && !row.querySelector('.item-desc').value) {
            row.querySelector('.item-desc').value = name;
          }
          recalculateTotals();
        }
      });
    }

    row.querySelectorAll('.item-qty, .item-price, .item-tax').forEach(input => {
      input.addEventListener('input', recalculateTotals);
    });

    const deleteBtn = row.querySelector('.delete-item-btn');
    if (deleteBtn) {
      deleteBtn.addEventListener('click', () => {
        const rows = itemsContainer.querySelectorAll('.invoice-item-row');
        if (rows.length > 1) {
          row.remove();
          recalculateTotals();
        } else {
          showToast('Invoice must have at least one line item.', 'error');
        }
      });
    }
  }

  // Bind initial rows
  itemsContainer.querySelectorAll('.invoice-item-row').forEach(bindRowEvents);

  if (discountInput) {
    discountInput.addEventListener('input', recalculateTotals);
  }

  // Add Item Row
  addItemBtn.addEventListener('click', () => {
    const firstRow = itemsContainer.querySelector('.invoice-item-row');
    if (!firstRow) return;
    const newRow = firstRow.cloneNode(true);

    // Reset values
    newRow.querySelector('.item-desc').value = '';
    newRow.querySelector('.item-qty').value = '1';
    newRow.querySelector('.item-price').value = '0.00';
    newRow.querySelector('.item-tax').value = '0';
    newRow.querySelector('.item-total-display').textContent = '0.00';
    const select = newRow.querySelector('.product-select');
    if (select) select.selectedIndex = 0;

    itemsContainer.appendChild(newRow);
    bindRowEvents(newRow);
    recalculateTotals();
  });

  // Form Submit Handler
  const invoiceForm = document.getElementById('create-invoice-form');
  if (invoiceForm) {
    invoiceForm.addEventListener('submit', async (e) => {
      e.preventDefault();

      const customerId = parseInt(document.getElementById('customer_id').value);
      const issueDate = document.getElementById('issue_date').value;
      const dueDate = document.getElementById('due_date').value;
      const statusVal = document.getElementById('invoice_status').value;
      const discount = parseFloat(discountInput ? discountInput.value : 0) || 0;
      const notes = document.getElementById('invoice_notes').value;
      const terms = document.getElementById('invoice_terms').value;

      if (!customerId) {
        showToast('Please select a customer.', 'error');
        return;
      }

      const items = [];
      const rows = itemsContainer.querySelectorAll('.invoice-item-row');
      let valid = true;

      rows.forEach(row => {
        const desc = row.querySelector('.item-desc').value.trim();
        const qty = parseFloat(row.querySelector('.item-qty').value);
        const price = parseFloat(row.querySelector('.item-price').value);
        const taxRate = parseFloat(row.querySelector('.item-tax').value) || 0;
        const productSelect = row.querySelector('.product-select');
        const prodId = productSelect && productSelect.value ? parseInt(productSelect.value) : null;

        if (!desc || isNaN(qty) || qty <= 0 || isNaN(price) || price < 0) {
          valid = false;
        }

        items.push({
          product_id: prodId,
          description: desc,
          quantity: qty,
          unit_price: price,
          tax_rate: taxRate,
        });
      });

      if (!valid || items.length === 0) {
        showToast('Please fill out all line item descriptions, quantities, and valid prices.', 'error');
        return;
      }

      const payload = {
        customer_id: customerId,
        issue_date: issueDate,
        due_date: dueDate,
        status: statusVal,
        currency: 'USD',
        discount_amount: discount,
        notes: notes || null,
        terms: terms || null,
        items: items,
      };

      try {
        const response = await fetch('/api/v1/invoices/', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify(payload),
        });

        if (!response.ok) {
          const err = await response.json();
          throw new Error(err.detail || 'Failed to create invoice');
        }

        const data = await response.json();
        showToast('Invoice created successfully!');
        window.location.href = `/invoices/${data.id}`;
      } catch (err) {
        showToast(err.message, 'error');
      }
    });
  }
}

// ============================================================================
// Payment Handler
// ============================================================================
function initPaymentForms() {
  const paymentForm = document.getElementById('record-payment-form');
  if (paymentForm) {
    paymentForm.addEventListener('submit', async (e) => {
      e.preventDefault();

      const invoiceId = parseInt(document.getElementById('payment_invoice_id').value);
      const amount = parseFloat(document.getElementById('payment_amount').value);
      const paymentDate = document.getElementById('payment_date').value;
      const method = document.getElementById('payment_method').value;
      const ref = document.getElementById('payment_reference').value;
      const notes = document.getElementById('payment_notes').value;

      if (isNaN(amount) || amount <= 0) {
        showToast('Payment amount must be greater than 0.', 'error');
        return;
      }

      try {
        const res = await fetch('/api/v1/payments/', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            invoice_id: invoiceId,
            amount: amount,
            payment_date: paymentDate,
            payment_method: method,
            reference_number: ref || null,
            notes: notes || null,
          }),
        });

        if (!res.ok) {
          const err = await res.json();
          throw new Error(err.detail || 'Failed to record payment');
        }

        showToast('Payment recorded successfully!');
        window.location.reload();
      } catch (err) {
        showToast(err.message, 'error');
      }
    });
  }
}

// ============================================================================
// Customer & Product AJAX Handlers
// ============================================================================
function initEntityForms() {
  // New Customer Form
  const customerForm = document.getElementById('create-customer-form');
  if (customerForm) {
    customerForm.addEventListener('submit', async (e) => {
      e.preventDefault();
      const formData = new FormData(customerForm);
      const payload = Object.fromEntries(formData.entries());

      try {
        const res = await fetch('/api/v1/customers/', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify(payload),
        });

        if (!res.ok) {
          const err = await res.json();
          throw new Error(err.detail || 'Failed to create customer');
        }

        showToast('Customer created successfully!');
        window.location.reload();
      } catch (err) {
        showToast(err.message, 'error');
      }
    });
  }

  // New Product Form
  const productForm = document.getElementById('create-product-form');
  if (productForm) {
    productForm.addEventListener('submit', async (e) => {
      e.preventDefault();
      const formData = new FormData(productForm);
      const payload = {
        name: formData.get('name'),
        sku: formData.get('sku') || null,
        description: formData.get('description') || null,
        unit_price: parseFloat(formData.get('unit_price')),
        tax_rate: parseFloat(formData.get('tax_rate')) || 0.0,
        unit: formData.get('unit') || 'item',
        is_active: formData.get('is_active') === 'true',
      };

      try {
        const res = await fetch('/api/v1/products/', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify(payload),
        });

        if (!res.ok) {
          const err = await res.json();
          throw new Error(err.detail || 'Failed to create product');
        }

        showToast('Product added successfully!');
        window.location.reload();
      } catch (err) {
        showToast(err.message, 'error');
      }
    });
  }
}

// Global helper for updating invoice status directly
async function updateInvoiceStatus(invoiceId, status) {
  try {
    const res = await fetch(`/api/v1/invoices/${invoiceId}/status?status_update=${status}`, {
      method: 'PATCH',
    });
    if (!res.ok) throw new Error('Failed to update status');
    showToast(`Invoice status updated to ${status}`);
    window.location.reload();
  } catch (err) {
    showToast(err.message, 'error');
  }
}

// Global helper for deleting customer
async function deleteCustomer(id) {
  if (!confirm('Are you sure you want to delete this customer? All associated invoices will also be removed.')) return;
  try {
    const res = await fetch(`/api/v1/customers/${id}`, { method: 'DELETE' });
    if (!res.ok) throw new Error('Failed to delete customer');
    showToast('Customer deleted');
    window.location.href = '/customers';
  } catch (err) {
    showToast(err.message, 'error');
  }
}

// Global helper for deleting product
async function deleteProduct(id) {
  if (!confirm('Are you sure you want to delete this product?')) return;
  try {
    const res = await fetch(`/api/v1/products/${id}`, { method: 'DELETE' });
    if (!res.ok) throw new Error('Failed to delete product');
    showToast('Product deleted');
    window.location.reload();
  } catch (err) {
    showToast(err.message, 'error');
  }
}

// Global helper for deleting invoice
async function deleteInvoice(id) {
  if (!confirm('Are you sure you want to delete this invoice?')) return;
  try {
    const res = await fetch(`/api/v1/invoices/${id}`, { method: 'DELETE' });
    if (!res.ok) throw new Error('Failed to delete invoice');
    showToast('Invoice deleted');
    window.location.href = '/invoices';
  } catch (err) {
    showToast(err.message, 'error');
  }
}
