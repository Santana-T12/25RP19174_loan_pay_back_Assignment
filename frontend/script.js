const API_URL = "http://127.0.0.1:8000";
let TOKEN = "";

/* REGISTER */
async function register() {
  const username = document.getElementById("r_username").value;
  const password = document.getElementById("r_password").value;

  const res = await fetch(API_URL + "/register", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ username, password })
  });

  const data = await res.json();
  alert(JSON.stringify(data));
}

/* LOGIN */
async function login() {
  const username = document.getElementById("l_username").value;
  const password = document.getElementById("l_password").value;

  const formData = new URLSearchParams();
  formData.append("username", username);
  formData.append("password", password);

  const res = await fetch(API_URL + "/token", {
    method: "POST",
    headers: {
      "Content-Type": "application/x-www-form-urlencoded"
    },
    body: formData
  });

  const data = await res.json();

  if (data.access_token) {
    TOKEN = data.access_token;
    alert("Login successful");
  } else {
    alert("Login failed");
  }
}

/* PREDICTION */
async function predict() {
  const income = document.getElementById("income").value;
  const loan_amount = document.getElementById("loan").value;

  const res = await fetch(API_URL + "/predict/single", {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      "Authorization": "Bearer " + TOKEN
    },
    body: JSON.stringify({
      income: Number(income),
      loan_amount: Number(loan_amount)
    })
  });

  const data = await res.json();
  document.getElementById("result").innerText =
    JSON.stringify(data, null, 2);
}
