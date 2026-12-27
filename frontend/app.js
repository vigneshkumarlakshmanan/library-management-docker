const $ = (id) => document.getElementById(id);
const api = (path, options={}) => fetch(`/api/${path}`, {
  headers: {"Content-Type":"application/json"}, ...options
}).then(async response => {
  const data = await response.json().catch(()=>({error:"Invalid server response"}));
  if (!response.ok) throw new Error(data.error || "Request failed");
  return data;
});
const toast = (message) => {
  $("toast").textContent = message; $("toast").classList.add("show");
  setTimeout(()=>$("toast").classList.remove("show"),2600);
};
const esc = (value) => String(value ?? "").replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
$("today").textContent = new Date().toLocaleDateString(undefined,{weekday:"short",month:"short",day:"numeric",year:"numeric"});

async function loadDashboard(){
  const d=await api("dashboard");
  $("totalBooks").textContent=d.total_books;
  $("availableBooks").textContent=d.available_copies;
  $("issuedBooks").textContent=d.issued_copies;
}
async function loadBooks(){
  const q=encodeURIComponent($("search").value.trim());
  const books=await api(`books${q?`?search=${q}`:""}`);
  $("bookCount").textContent=`${books.length} result(s)`;
  $("booksBody").innerHTML=books.length?books.map(b=>`
    <tr><td><div class="book-title"><span class="book-cover">B</span><span>${esc(b.title)}<br><small class="muted">${esc(b.author)}</small></span></div></td>
    <td>${esc(b.isbn||"—")}</td><td>${esc(b.category||"General")}</td>
    <td><span class="pill">${b.available_copies} / ${b.total_copies}</span></td>
    <td><button class="action" onclick="editBook(${b.id})">Edit</button>
    <button class="action" onclick="openIssue(${b.id},'${esc(b.title).replace(/'/g,"&#39;")}')" ${b.available_copies<1?"disabled":""}>Issue</button>
    <button class="action danger" onclick="deleteBook(${b.id})">Delete</button></td></tr>`).join(""):`<tr><td colspan="5" class="empty">No books found. Add your first book.</td></tr>`;
}
async function loadLoans(){
  const loans=await api("loans");
  $("loansBody").innerHTML=loans.length?loans.map(l=>`
    <tr><td>${esc(l.title)}</td><td>${esc(l.borrower)}</td><td>${esc(l.issued_at)}</td>
    <td><span class="pill ${l.status==="ISSUED"?"issued":""}">${l.status}</span></td>
    <td>${l.status==="ISSUED"?`<button class="action" onclick="returnBook(${l.id})">Return book</button>`:"—"}</td></tr>`).join(""):`<tr><td colspan="5" class="empty">No issue activity yet.</td></tr>`;
}
async function refresh(){try{await Promise.all([loadDashboard(),loadBooks(),loadLoans()]);}catch(e){toast(e.message);}}
function clearBookForm(){ $("bookForm").reset(); $("bookId").value=""; $("copies").value=1; $("formError").textContent=""; }
$("addBtn").onclick=()=>{clearBookForm();$("dialogTitle").textContent="Add a book";$("bookDialog").showModal();};
$("closeDialog").onclick=()=>$("bookDialog").close();
$("closeIssue").onclick=()=>$("issueDialog").close();
$("search").addEventListener("input",()=>loadBooks().catch(e=>toast(e.message)));

window.editBook=async(id)=>{
  try{
    const books=await api("books");const b=books.find(x=>x.id===id);if(!b)return;
    $("bookId").value=b.id;$("title").value=b.title;$("author").value=b.author;
    $("isbn").value=b.isbn||"";$("category").value=b.category||"";
    $("copies").value=b.total_copies;$("formError").textContent="";
    $("dialogTitle").textContent="Edit book";$("bookDialog").showModal();
  }catch(e){toast(e.message);}
};
$("bookForm").onsubmit=async(e)=>{
  e.preventDefault();const id=$("bookId").value;
  const body={title:$("title").value,author:$("author").value,isbn:$("isbn").value,category:$("category").value||"General",total_copies:Number($("copies").value)};
  try{
    await api(id?`books/${id}`:"books",{method:id?"PUT":"POST",body:JSON.stringify(body)});
    $("bookDialog").close();toast(id?"Book updated":"Book added");await refresh();
  }catch(err){$("formError").textContent=err.message;}
};
window.deleteBook=async(id)=>{
  if(!confirm("Delete this book? This cannot be undone."))return;
  try{await api(`books/${id}`,{method:"DELETE"});toast("Book deleted");await refresh();}catch(e){toast(e.message);}
};
window.openIssue=(id,title)=>{
  $("issueBookId").value=id;$("issueBookTitle").textContent=title;
  $("borrower").value="";$("issueError").textContent="";$("issueDialog").showModal();
};
$("issueForm").onsubmit=async(e)=>{
  e.preventDefault();
  try{await api(`books/${$("issueBookId").value}/issue`,{method:"POST",body:JSON.stringify({borrower:$("borrower").value})});$("issueDialog").close();toast("Book issued");await refresh();}
  catch(err){$("issueError").textContent=err.message;}
};
window.returnBook=async(id)=>{
  try{await api(`loans/${id}/return`,{method:"POST"});toast("Book returned");await refresh();}catch(e){toast(e.message);}
};
$("refreshLoans").onclick=()=>loadLoans().catch(e=>toast(e.message));
refresh();
