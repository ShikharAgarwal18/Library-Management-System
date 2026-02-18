/**
 * Client-side validation for Library Management System
 */

// Login form validation
function validateLoginForm() {
    clearErrors();
    let isValid = true;

    const username = document.getElementById('username');
    const password = document.getElementById('password');

    if (!username || !username.value.trim()) {
        showError('username', 'Username is required');
        isValid = false;
    }

    if (!password || !password.value.trim()) {
        showError('password', 'Password is required');
        isValid = false;
    }

    return isValid;
}

// Book form validation (Add/Update)
function validateBookForm() {
    clearErrors();
    let isValid = true;
    const currentYear = new Date().getFullYear();

    const fields = [
        { id: 'title', errId: 'title', msg: 'Title is required' },
        { id: 'author', errId: 'author', msg: 'Author / Director is required' },
        { id: 'isbn', errId: 'isbn', msg: 'ISBN / UPC / Serial No is required' },
        { id: 'publisher', errId: 'publisher', msg: 'Publisher / Studio is required' },
        { id: 'category', errId: 'category', msg: 'Category / Genre is required' },
    ];

    fields.forEach(f => {
        const el = document.getElementById(f.id);
        if (el && !el.value.trim()) {
            showError(f.errId, f.msg);
            isValid = false;
        }
    });

    const year = document.getElementById('publication_year');
    if (year) {
        if (!year.value) {
            showError('year', 'Year is required');
            isValid = false;
        } else if (parseInt(year.value) < 1800 || parseInt(year.value) > currentYear) {
            showError('year', `Year must be between 1800 and ${currentYear}`);
            isValid = false;
        }
    }

    return isValid;
}

// Membership form validation
function validateMembershipForm() {
    clearErrors();
    let isValid = true;

    const username = document.getElementById('username');
    if (!username || !username.value.trim()) {
        showError('username', 'Username is required');
        isValid = false;
    }

    return isValid;
}

// New User form validation
function validateNewUserForm() {
    clearErrors();
    let isValid = true;

    const name = document.getElementById('name');
    const username = document.getElementById('username');
    const password = document.getElementById('password');

    if (!name || !name.value.trim()) {
        showError('name', 'Full name is required');
        isValid = false;
    }

    if (!username || !username.value.trim()) {
        showError('username', 'Username is required');
        isValid = false;
    }

    if (!password || !password.value.trim()) {
        showError('password', 'Password is required');
        isValid = false;
    } else if (password.value.length < 6) {
        showError('password', 'Password must be at least 6 characters');
        isValid = false;
    }

    return isValid;
}

// Search form validation — at least one field must be filled
function validateSearchForm() {
    const searchBy = document.getElementById('search_by');
    const searchValue = document.getElementById('search_value');
    const errorEl = document.getElementById('search-error');

    const hasFilter = searchBy && searchBy.value.trim();
    const hasValue = searchValue && searchValue.value.trim();

    if (!hasFilter && !hasValue) {
        if (errorEl) errorEl.textContent = 'Please enter a search term or select a filter category before searching.';
        return false;
    }
    if (errorEl) errorEl.textContent = '';
    return true;
}

// Book selection validation (search results)
function validateBookSelection() {
    const selected = document.querySelector('input[name="book_id"]:checked');
    const errorEl = document.getElementById('book-select-error');
    if (!selected) {
        if (errorEl) errorEl.textContent = 'Please select a book by clicking the radio button in the last column.';
        return false;
    }
    if (errorEl) errorEl.textContent = '';
    return true;
}

// Issue form validation
function validateIssueForm() {
    clearErrors();
    let isValid = true;

    const issueDate = document.getElementById('issue_date');
    const returnDate = document.getElementById('return_date');

    if (!issueDate || !issueDate.value) {
        showError('issue-date', 'Issue date is required');
        isValid = false;
    }

    if (!returnDate || !returnDate.value) {
        showError('return-date', 'Return date is required');
        isValid = false;
    }

    if (issueDate && issueDate.value && returnDate && returnDate.value) {
        const issue = new Date(issueDate.value + 'T00:00:00');
        const ret = new Date(returnDate.value + 'T00:00:00');
        const today = new Date();
        today.setHours(0, 0, 0, 0);

        if (issue < today) {
            showError('issue-date', 'Issue date cannot be in the past');
            isValid = false;
        }

        if (ret < issue) {
            showError('return-date', 'Return date cannot be before the issue date');
            isValid = false;
        }

        const maxReturn = new Date(issue);
        maxReturn.setDate(maxReturn.getDate() + 15);

        if (ret > maxReturn) {
            showError('return-date', 'Return date cannot be more than 15 days from the issue date');
            isValid = false;
        }
    }

    return isValid;
}

// Return book form validation
function validateReturnForm() {
    clearErrors();
    let isValid = true;

    const serialNumber = document.getElementById('serial_number');
    const returnDate = document.getElementById('return_date');

    if (!serialNumber || !serialNumber.value.trim()) {
        showError('serial-number', 'Serial Number is required');
        isValid = false;
    }

    if (!returnDate || !returnDate.value) {
        showError('return-date', 'Return date is required');
        isValid = false;
    }

    return isValid;
}

// Fine pay form validation
function validateFinePayForm() {
    const finePaidCheckbox = document.getElementById('fine_paid');
    if (!finePaidCheckbox) return true;
    const fineAmount = parseFloat(finePaidCheckbox.getAttribute('data-fine-amount') || '0');
    if (fineAmount > 0 && !finePaidCheckbox.checked) {
        alert('Please check the "Fine Paid" checkbox to confirm payment before completing the return.');
        return false;
    }
    return true;
}

// Helper function to show error message
function showError(fieldId, message) {
    const errorSpan = document.getElementById(`${fieldId}-error`);
    if (errorSpan) {
        errorSpan.textContent = message;
    }

    const field = document.getElementById(fieldId);
    if (field) {
        field.style.borderColor = '#dc3545';
    }
}

// Helper function to clear all errors
function clearErrors() {
    document.querySelectorAll('.error-text').forEach(el => {
        el.textContent = '';
    });

    document.querySelectorAll('input, select, textarea').forEach(el => {
        el.style.borderColor = '';
    });
}

// Auto-update return date max when issue date changes (issue book page)
function setupIssueDateListener() {
    const issueDate = document.getElementById('issue_date');
    const returnDate = document.getElementById('return_date');

    if (issueDate && returnDate) {
        issueDate.addEventListener('change', function () {
            const issue = new Date(this.value + 'T00:00:00');
            const maxReturn = new Date(issue);
            maxReturn.setDate(maxReturn.getDate() + 15);

            const year = maxReturn.getFullYear();
            const month = String(maxReturn.getMonth() + 1).padStart(2, '0');
            const day = String(maxReturn.getDate()).padStart(2, '0');
            const maxStr = `${year}-${month}-${day}`;

            returnDate.min = this.value;
            returnDate.max = maxStr;

            // Clamp current value if out of range
            if (!returnDate.value || new Date(returnDate.value + 'T00:00:00') > maxReturn) {
                returnDate.value = maxStr;
            }
            if (new Date(returnDate.value + 'T00:00:00') < issue) {
                returnDate.value = this.value;
            }
        });
    }
}

// Initialize on page load
document.addEventListener('DOMContentLoaded', function () {
    setupIssueDateListener();

    // Set dynamic max year on publication_year fields
    const yearField = document.getElementById('publication_year');
    if (yearField) {
        yearField.max = new Date().getFullYear();
    }
});