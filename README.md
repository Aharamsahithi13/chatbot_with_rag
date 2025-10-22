# 🤖 Auto-Mate — Chatbot with RAG

Auto-Mate is an intelligent Streamlit-based chatbot that transforms natural language queries into actionable SQL commands.  
It connects to a MySQL database, executes generated queries, provides insights, and forecasts business metrics like revenue trends — all using Retrieval-Augmented Generation (RAG) and Llama 3.

---

## 🚀 Features

- 🧠 **Natural Language to SQL** — Converts user questions into MySQL queries automatically.
- 🗃️ **MySQL Integration** — Executes generated SQL queries on your connected database.
- 📊 **Forecasting** — Uses Linear Regression to predict future trends (e.g., revenue).
- 🪄 **LLM Integration** — Powered by [Llama 3](https://ollama.com/library/llama3) via Ollama for intelligent query understanding.
- 🧾 **Query Logging** — Every user query is stored in a MySQL table (`user_queries`) for analysis.
- 💬 **General Chat Support** — Handles non-database queries using Llama.
- 🖼️ **Interactive UI** — Built with Streamlit for a simple and elegant interface.

---

## 🧩 Project Structure

```

📁 chatbot_with_rag/
│
├── app.py                # Main Streamlit app
├── functions.py          # Core logic (SQL generation, classification, LLM calls)
├── database.py           # MySQL connection and execution helpers
├── configure.py          # Database credentials
├── requirements.txt      # Project dependencies
├── README.md             # Project documentation
└── .gitignore            # Ignored cache & environment files

````

---

## ⚙️ Setup Instructions

### 1️⃣ Clone the Repository
```bash
git clone https://github.com/Aharamsahithi13/chatbot_with_rag.git
cd chatbot_with_rag
````

### 2️⃣ Create and Activate a Virtual Environment

```bash
python -m venv venv
source venv/bin/activate        # For Linux/Mac
venv\Scripts\activate           # For Windows
```

### 3️⃣ Install Dependencies

```bash
pip install -r requirements.txt
```

### 4️⃣ Configure Database

In your **`configure.py`**, provide your MySQL credentials:

```python
MYSQL_HOST = "localhost"
MYSQL_USER = "root"
MYSQL_PASSWORD = "your_password"
MYSQL_DATABASE = "your_database"
```

---

## 🗄️ Create Required Table

Before running, create this table to store user queries:

```sql
CREATE TABLE user_queries (
    id INT AUTO_INCREMENT PRIMARY KEY,
    query_text TEXT NOT NULL,
    created_on TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

---

## 🧠 Run the App

Start the Streamlit app:

```bash
streamlit run app.py
```

Then open the provided URL (usually [http://localhost:8501](http://localhost:8501)).

---

##  Example Queries

Try typing:

```
Show total revenue by year
Which workshop generated the highest income last quarter?
Predict revenue for the next 3 years
Show customers who drove more than 1 lakh kilometers
```

---

##  Output

* **Generated SQL** is shown in the app.
* **Result tables** and **forecast charts** are displayed visually.
* **User queries** are logged in the MySQL `user_queries` table.
* **General questions** (non-database) are answered using Llama 3.

## Dependencies

* `streamlit`
* `pandas`
* `matplotlib`
* `numpy`
* `scikit-learn`
* `pymysql`
* `ollama`

Install all with:

```bash
pip install -r requirements.txt
```



Would you like me to add a **“How to connect Ollama with Streamlit”** section too — so that new users can install and run the Llama 3 model locally (for offline use)?
```
