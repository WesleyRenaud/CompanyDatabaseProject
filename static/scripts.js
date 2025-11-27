// Update footer year dynamically
document.getElementById("year").textContent = new Date().getFullYear();
// Get the current page name
const pageName = window.location.pathname.split("/").pop();

// Fade out flash messages smoothly
document.querySelectorAll('#flash-messages .flash').forEach(flash => {
setTimeout(() => {
   flash.classList.add('fade-out');
   setTimeout(() => flash.remove(), 400);
}, 3000);
});

// Dynamic filtering without refreshing
const filterDropdown = document.getElementById('filter');
if (filterDropdown && pageName == 'home') {
      filterDropdown.addEventListener('change', () => {
      const selectedDept = filterDropdown.value;
      document.querySelectorAll('#table-body .table-row').forEach(row => {
         const dept = row.getAttribute('employee-department');
         row.style.display = (selectedDept === 'All' || dept === selectedDept) ? '' : 'none';
      });
   });
}

function filterEmployees() {
   const searchTerm = document.getElementById('employee-search').value.toLowerCase();
   const departmentFilter = document.getElementById('filter').value;
   const rows = document.querySelectorAll('#table-body .table-row');

   rows.forEach(row => {
      const name = row.querySelector('.employee-name').textContent.toLowerCase();
      const dept = row.dataset.department;

      const matchesName = name.includes(searchTerm);
      const matchesDept = departmentFilter === 'All' || dept === departmentFilter;

      if (matchesName && matchesDept) {
         row.style.display = '';
      } else{
         row.style.display = 'none';
      }
   });
}

// Event listeners for live filtering
const employeeSearch = document.getElementById('employee-search')
if (employeeSearch) {
   employeeSearch.addEventListener('input', filterEmployees);
}
const departmentFilter = document.getElementById('filter'); 
if (departmentFilter) {
   departmentFilter.addEventListener('change', filterEmployees);
}

function sortEmployees() {
   const sortValue = document.getElementById('sort-by').value;
   const tableBody = document.getElementById('table-body');
   const rows = Array.from(tableBody.querySelectorAll('.table-row'));

   // Whitelist of allowed columns
   const whitelist = ['name', 'hours'];

   let column, direction;

   if (sortValue.startsWith('name')) {
      column = 'name';
   } else if (sortValue.startsWith('hours')) {
      column = 'hours';
   }
   else {
      return;
   }

   if (sortValue.endsWith('asc')) {
      direction = 1;
   }
   else {
      direction = -1;
   }

   rows.sort((a, b) => {
      let valA, valB;

      if (column === 'name') {
         valA = a.querySelector('.employee-name').textContent.toLowerCase();
         valB = b.querySelector('.employee-name').textContent.toLowerCase();
      } else if (column === 'hours') {
         valA = parseFloat(a.querySelector('.employee-hours').textContent);
         valB = parseFloat(b.querySelector('.employee-hours').textContent);
      }

      if (valA < valB) {
         return -1 * direction;
      }
      else if (valA > valB) {
         return 1 * direction;
      }
      return 0;
   });

   // Re-append sorted rows
   rows.forEach(row => tableBody.appendChild(row));
}

function sortProjects() {
   const sortValue = document.getElementById('sort-by').value;
   const tableBody = document.getElementById('table-body');
   const rows = Array.from(tableBody.querySelectorAll('.table-row'));

   // Whitelist of allowed columns
   const whitelist = ['headcount', 'hours'];

   let column, direction;

   if (sortValue.startsWith('headcount')) {
      column = 'headcount';
   } else if (sortValue.startsWith('hours')) {
      column = 'hours';
   }
   else {
      return;
   }

   if (sortValue.endsWith('asc')) {
      direction = 1;
   }
   else {
      direction = -1;
   }

   rows.sort((a, b) => {
      let valA, valB;

      if (column === 'headcount') {
         valA = parseFloat(a.querySelector('.project-headcount').textContent);
         valB = parseFloat(b.querySelector('.project-headcount').textContent);
      } else if (column === 'hours') {
         valA = parseFloat(a.querySelector('.project-total-hours').textContent);
         valB = parseFloat(b.querySelector('.project-total-hours').textContent);
      }

      if (valA < valB) {
         return -1 * direction;
      }
      else if (valA > valB) {
         return 1 * direction;
      }
      return 0;
   });

   // Re-append sorted rows
   rows.forEach(row => tableBody.appendChild(row));
}

const sortBy = document.getElementById('sort-by')
if (sortBy) {
   if (pageName == 'home') {
      sortBy.addEventListener('change', sortEmployees);
   }
   else {
      sortBy.addEventListener('change', sortProjects);
   }
}


const exportCsv = document.getElementById('export-csv')
if (exportCsv) {
   exportCsv.addEventListener('click', () => {
      exportTableToCSV('employee-table');
   });
}

// CSV export
function exportTableToCSV(tableId, filename = "employees.csv") {
   const table = document.getElementById(tableId);
   const rows = table.querySelectorAll('tr');
   let csvContent = '';

   rows.forEach(row => {
      const cols = row.querySelectorAll('th, td');
      const rowData = Array.from(cols).map(col => `"${col.innerText}"`).join(',');
      csvContent += rowData + '\n';
   });

   const blob = new Blob([csvContent], { type: 'text/csv;charset=utf-8;' });
   const link = document.createElement('a');
   link.href = URL.createObjectURL(blob);
   link.setAttribute('download', filename);
   link.click();
}