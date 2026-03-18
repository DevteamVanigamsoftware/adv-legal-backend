import pandas as pd
import psycopg2

# Connect to the PostgreSQL database
conn = psycopg2.connect(
    host="127.0.0.1",
    port="5432",
    database="aavanam2",
    user="postgres",
    password="postgres"
)

# Create a cursor object
cursor = conn.cursor()

# Execute the SQL query
query = "SELECT * FROM files_catalogtable WHERE contract_type=''"
cursor.execute(query)

# Fetch all the rows from the query result
rows = cursor.fetchall()

# Get the column names from the cursor description
columns = [desc[0] for desc in cursor.description]

# Create a DataFrame from the rows and columns
df = pd.DataFrame(rows, columns=columns)

# Close the cursor and database connection
cursor.close()
conn.close()

# Export the DataFrame to a CSV file
# df.to_csv('output.csv', index=False)

# Export the DataFrame to an Excel file
df.to_excel('output.xlsx', index=False)
