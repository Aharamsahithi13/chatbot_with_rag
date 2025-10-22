import re
from functools import lru_cache
import ollama
from database import execute_sql

def call_llama(prompt: str) -> str:
    """Call LLM (Llama 3) and return response content."""
    response = ollama.chat(
        model="llama3",
        messages=[
            {"role": "system", "content": "You are an expert SQL developer and assistant. Respond appropriately based on context."},
            {"role": "user", "content": prompt}
        ]
    )
    return response["message"]["content"]

@lru_cache(maxsize=50)
def cached_execute_sql(sql: str):
    return execute_sql(sql)

def clean_sql(sql: str) -> str:
    sql = re.sub(r"`", "", sql)
    sql = re.sub(r"^.*?(SELECT|INSERT|UPDATE|DELETE|SHOW|DESCRIBE)", r"\1", sql, flags=re.IGNORECASE|re.DOTALL)
    sql = re.sub(r";.*$", ";", sql, flags=re.DOTALL)
    sql = " ".join(sql.split())
    return sql.strip()

def retrieve_context(query: str) -> str:
    """Retrieve relevant context from the knowledge base."""
    knowledge_base = {
        "database_schema": """
        TABLES & COLUMNS:
        1. customer_vehicle_info (customer_id, customer_name, customer_mobile, customer_vehicle_number, vehicle_type, manufactured_year, kilometer_driven, city, state)
        2. vehicle_service_summary (vehicle_svc_summary_id, customer_id, vehicle_svc_id, service_date, total_amt, svc_done_dt, kilometer_driven, service_status, location_name)
        3. vehicle_service_details (vehicle_svc_details_id, vehicle_svc_id, service_type_cd, service_desc, amount)
        4. job_card_details (job_card_id, customer_id, vehicle_svc_id, created_on, problem_desc)
        5. employee_info (employee_id, workshop_id, first_name, last_name, designation)
        6. workshop_info (workshop_id, workshop_name, city, state)

        JOIN KEYS:
        - customer_vehicle_info.customer_id → vehicle_service_summary.customer_id
        - vehicle_service_summary.vehicle_svc_id → vehicle_service_details.vehicle_svc_id
        - vehicle_service_summary.customer_id → job_card_details.customer_id
        - vehicle_service_summary.vehicle_svc_id → job_card_details.vehicle_svc_id
        - employee_info.workshop_id → workshop_info.workshop_id

        IMPORTANT:
        - There is NO table named 'services'. Always use 'vehicle_service_details' or 'vehicle_service_summary'.
        - There is NO column named 'total_services'. To count services, use COUNT(vehicle_svc_id) or COUNT(*).
        - There is NO column named 'revenue'. Use total_amt for revenue calculations.
        - To sum amounts, use SUM(amount) or SUM(total_amt).
        - customer_vehicle_info does NOT have a vehicle_svc_id column. Use customer_id for joins.
        - The correct column for service type is 'service_type_cd' in vehicle_service_details, NOT 'service_type'.
        - The correct column for service description is 'service_desc' in vehicle_service_details, NOT 'description'.
        - The correct column for kilometers driven is 'kilometer_driven' in vehicle_service_summary, NOT 'kilometers_run'.
        - The correct column for vehicle identification is 'customer_vehicle_number' in customer_vehicle_info, NOT 'vehicle_vin'.
        - Always define table aliases in the FROM and JOIN clauses. For example: FROM vehicle_service_summary vss
        - For "last quarter", use QUARTER(service_date) and YEAR(service_date) to filter for the previous quarter.
        - For "brand of engine oil", use vehicle_service_details.service_desc LIKE '%oil%'.
          To extract the brand name, use SUBSTRING_INDEX(service_desc, ' ', 1).
        - For "service history", join customer_vehicle_info, vehicle_service_summary, and vehicle_service_details.
          Filter by customer_vehicle_number to get the history for a specific vehicle.
        - For "kilometers run", use the kilometer_driven column in vehicle_service_summary.
        - For "revenue trend", use SUM(vehicle_service_summary.total_amt) grouped by YEAR(service_date) or YEAR(svc_done_dt).
          Example:
          SELECT YEAR(vss.service_date) AS year, SUM(vss.total_amt) AS revenue
          FROM vehicle_service_summary vss
          GROUP BY YEAR(vss.service_date)
          ORDER BY year;
        - For "revenue prediction", extract historical revenue data by year:
          SELECT YEAR(vss.service_date) AS year, SUM(vss.total_amt) AS revenue
          FROM vehicle_service_summary vss
          GROUP BY YEAR(vss.service_date)
          ORDER BY year;
        """,
        "business_rules": """
        - "service cost" → vehicle_service_summary.total_amt
        - "average cost" → AVG(vehicle_service_summary.total_amt)
        - "general service" →
            vehicle_service_details.service_type_cd IN ('GENERAL', 'GENERAL CHECK UP')
            OR vehicle_service_details.service_desc LIKE '%GENERAL%'
            OR vehicle_service_details.service_desc LIKE '%CHECK UP%'
            OR vehicle_service_details.service_desc LIKE '%MAINTENANCE%'
            OR vehicle_service_details.service_desc LIKE '%WASHING%'
            OR vehicle_service_details.service_desc LIKE '%CLEANING%'
            OR vehicle_service_details.service_desc LIKE '%ALIGNMENT%'
            OR vehicle_service_details.service_desc LIKE '%BALANCING%'
        - "percent of general service" →
            (Number of general services / Total number of services) * 100
        - "unique visitors last quarter" →
            COUNT(DISTINCT vss.customer_id) FROM vehicle_service_summary vss
            WHERE QUARTER(vss.service_date) = QUARTER(CURRENT_DATE - INTERVAL 3 MONTH)
            AND YEAR(vss.service_date) = YEAR(CURRENT_DATE - INTERVAL 3 MONTH)
        - "last quarter" → filter by QUARTER(service_date) and YEAR(service_date), handle Q1 year change
        - "service history" →
            SELECT vss.service_date, vsd.service_type_cd, vsd.service_desc, vss.total_amt
            FROM customer_vehicle_info cvi
            JOIN vehicle_service_summary vss ON cvi.customer_id = vss.customer_id
            JOIN vehicle_service_details vsd ON vss.vehicle_svc_id = vsd.vehicle_svc_id
            WHERE cvi.customer_vehicle_number = '<vehicle_number>'
            ORDER BY vss.service_date DESC;
        - "brand of engine oil" → vehicle_service_details.service_desc LIKE '%oil%'
          To extract the brand name, use SUBSTRING_INDEX(service_desc, ' ', 1)
        - "kilometers run" → vehicle_service_summary.kilometer_driven
        - "revenue trend" → SUM(vehicle_service_summary.total_amt) grouped by YEAR(service_date) or YEAR(svc_done_dt)
          Example:
          SELECT YEAR(vss.service_date) AS year, SUM(vss.total_amt) AS revenue
          FROM vehicle_service_summary vss
          GROUP BY YEAR(vss.service_date)
          ORDER BY year;
        - "revenue prediction" →
          1. Extract historical revenue data by year:
             SELECT YEAR(vss.service_date) AS year, SUM(vss.total_amt) AS revenue
             FROM vehicle_service_summary vss
             GROUP BY YEAR(vss.service_date)
             ORDER BY year;
          2. Use a forecasting model (e.g., LinearRegression) to predict revenue for the next 3 years.
        - "vehicle brand" (Audi, BMW, Toyota, etc.) → match using customer_vehicle_info.vehicle_type LIKE '%<brand>%'
        - Always join tables using correct keys (customer_id, vehicle_svc_id, workshop_id)
        - The correct column for kilometers driven is 'kilometer_driven' in vehicle_service_summary, NOT 'kilometers_run'.
        - To find customers who have run more than 1 lakh kilometers, use:
          SELECT COUNT(DISTINCT cvi.customer_id)
          FROM customer_vehicle_info cvi
          JOIN vehicle_service_summary vss ON cvi.customer_id = vss.customer_id
          WHERE vss.kilometer_driven > 100000;
        """
    }

    query_lower = query.lower()
    context = []

    if any(word in query_lower for word in ["schema", "tables", "columns", "join"]):
        context.append(knowledge_base["database_schema"])
    if any(word in query_lower for word in ["rules", "business", "service cost", "general service", "unique visitors", "last quarter", "brand", "oil", "service history", "kilometers", "kilometer", "revenue", "trend", "prediction"]):
        context.append(knowledge_base["business_rules"])

    return "\n".join(context)

def classify_query(query: str) -> str:
    query_lower = query.lower()

    # Database query keywords
    database_keywords = [
        "service", "cost", "customer", "revenue", "workshop", "vehicle", "engine", "oil",
        "kilometer", "trend", "predict", "forecast", "history", "brand", "unique visitors", "last quarter"
    ]

    # Check if the query contains any database-related keywords
    if any(keyword in query_lower for keyword in database_keywords):
        return "ramp_data"
    else:
        return "general"

def generate_sql(query: str) -> str:
    context = retrieve_context(query)
    database_schema = f"""
    {context}
    User Query: '{query}'
    Instructions:
    - Return ONLY the SQL statement.
    - Do NOT include any explanations, commentary, or backticks.
    - Ensure the SQL is valid for MySQL.
    - Use the correct table names: 'vehicle_service_details', 'vehicle_service_summary', etc.
    - Use the correct join keys as specified in the JOIN KEYS section.
    - For "general service", use the conditions specified in the business rules.
    - For "percent of general service", calculate as (Number of general services / Total number of services) * 100.
    - Join vehicle_service_details and vehicle_service_summary on vehicle_svc_id.
    - The correct column for service type is 'service_type_cd' in vehicle_service_details, NOT 'service_type'.
    - The correct column for service description is 'service_desc' in vehicle_service_details, NOT 'description'.
    - The correct column for kilometers driven is 'kilometer_driven' in vehicle_service_summary, NOT 'kilometers_run'.
    - The correct column for vehicle identification is 'customer_vehicle_number' in customer_vehicle_info, NOT 'vehicle_vin'.
    - Always define table aliases in the FROM and JOIN clauses. For example: FROM vehicle_service_summary vss
    - For "last quarter", use QUARTER(service_date) and YEAR(service_date) to filter for the previous quarter.
    - For "brand of engine oil", use vehicle_service_details.service_desc LIKE '%oil%'.
      To extract the brand name, use SUBSTRING_INDEX(service_desc, ' ', 1).
    - For "service history", join customer_vehicle_info, vehicle_service_summary, and vehicle_service_details.
      Filter by customer_vehicle_number to get the history for a specific vehicle.
    - For "kilometers run", use the kilometer_driven column in vehicle_service_summary.
    - For "revenue trend", use SUM(vehicle_service_summary.total_amt) grouped by YEAR(service_date) or YEAR(svc_done_dt).
      Example:
      SELECT YEAR(vss.service_date) AS year, SUM(vss.total_amt) AS revenue
      FROM vehicle_service_summary vss
      GROUP BY YEAR(vss.service_date)
      ORDER BY year;
    - For "revenue prediction", extract historical revenue data by year:
      SELECT YEAR(vss.service_date) AS year, SUM(vss.total_amt) AS revenue
      FROM vehicle_service_summary vss
      GROUP BY YEAR(vss.service_date)
      ORDER BY year;
    - There is NO column named 'revenue'. Use total_amt for revenue calculations.
    - Always include YEAR(service_date) in the GROUP BY clause for revenue trend queries.
    """
    response = call_llama(database_schema)
    sql = clean_sql(response)
    return sql

def format_answer(query: str, result) -> str:
    """Convert raw SQL results into natural English using LLM with RAG."""
    import pandas as pd
    if not result:
        return "I could not find any data for that query."
    if isinstance(result, str):
        return result
    df = pd.DataFrame(result)
    result_preview = df.to_string(index=False)
    context = retrieve_context(query)
    prompt = f"""
    {context}
    Convert the following SQL query result into a short, clear English answer.
    Keep it concise and user-friendly.
    Always mention amounts in rupees (₹) where relevant.
    User Query: {query}
    SQL Result:
    {result_preview}
    Answer:
    """
    response = call_llama(prompt)
    return response.strip()

def store_user_query(query: str):
    """Store user query into user_queries table."""
    try:
        # ✅ Use plain string formatting for compatibility
        safe_query = query.replace("'", "''")  # escape single quotes
        sql = f"INSERT INTO user_queries (query_text) VALUES ('{safe_query}')"
        execute_sql(sql)
        print("✅ User query stored successfully.")
    except Exception as e:
        print(f"❌ Failed to store query: {e}")
