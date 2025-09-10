async function loadMembers() {
    try {
      const response = await fetch('/members');
      const members = await response.json();
      const tbody = document.querySelector('#members-table tbody');
      tbody.innerHTML = '';
  
      members.forEach(member => {
        const row = document.createElement('tr');
        row.innerHTML = `
          <td>${member.id || ''}</td>
          <td>${member.member_name || ''}</td>
          <td>${member.age || ''}</td>
          <td>${member.gender || ''}</td>
          <td>${member.phone_number || ''}</td>
          <td>${member.email || ''}</td>
          <td>${member.membership_type || ''}</td>
          <td>${member.join_date || ''}</td>
          <td>
            <button onclick="editMember(${member.id})">Edit</button>
            <button onclick="deleteMember(${member.id})">Delete</button>
            <button onclick="deactivateMember(${member.id})">Deactivate</button>
           </td>

        `;
        tbody.appendChild(row);
      });
    } catch (error) {
      console.error("Error loading members:", error);
    }
  }
  
  function deactivateMember(id) {
    fetch(`/deactivate_member/${id}`, {
      method: 'POST'
    })
    .then(response => {
      if (response.ok) {
        alert("Member deactivated!");
        location.reload(); 
      } else {
        alert("Error deactivating member.");
      }
    });
  }
  
  
  function searchMembers() {
    let input = document.getElementById('searchBar').value.toLowerCase();
    let rows = document.querySelectorAll('#members-table tbody tr');
  
    rows.forEach(row => {
      let text = row.innerText.toLowerCase();
      row.style.display = text.includes(input) ? '' : 'none';
    });
  }
  
  function editMember(id) {
    const row = Array.from(document.querySelectorAll("#members-table tbody tr"))
                     .find(r => r.children[0].textContent == id);
    if (row) {
      document.getElementById("edit-id").value = id;
      document.getElementById("edit-name").value = row.children[1].textContent;
      document.getElementById("edit-age").value = row.children[2].textContent;
      document.getElementById("edit-gender").value = row.children[3].textContent;
      document.getElementById("edit-phone").value = row.children[4].textContent;
      document.getElementById("edit-email").value = row.children[5].textContent;
      document.getElementById("edit-membership").value = row.children[6].textContent;
  
      document.getElementById("editModal").style.display = "flex";
    }
  }
  
  function closeEditModal() {
    document.getElementById("editModal").style.display = "none";
  }
  
  async function submitEdit(event) {
    event.preventDefault();
    const id = document.getElementById("edit-id").value;
    const updatedData = {
      member_name: document.getElementById("edit-name").value,
      age: document.getElementById("edit-age").value,
      gender: document.getElementById("edit-gender").value,
      phone_number: document.getElementById("edit-phone").value,
      email: document.getElementById("edit-email").value,
      membership_type: document.getElementById("edit-membership").value
    };
  
    try {
      const res = await fetch(`/update_member/${id}`, {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(updatedData)
      });
  
      const result = await res.json();
      if (result.success) {
        alert("Member updated successfully!");
        closeEditModal();
        loadMembers();
      } else {
        alert("Update failed.");
      }
    } catch (error) {
      console.error("Update error:", error);
    }
  }
  
  async function deleteMember(id) {
    if (confirm("Are you sure you want to delete this member?")) {
      try {
        const response = await fetch(`/delete_member/${id}`, { method: 'DELETE' });
        const result = await response.json();
        if (result.success) {
          alert("Member deleted successfully!");
          loadMembers();
        } else {
          alert("Delete failed.");
        }
      } catch (error) {
        console.error("Delete error:", error);
      }
    }
  }
  
  document.addEventListener('DOMContentLoaded', loadMembers);
  