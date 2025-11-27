from flask import Flask, flash, redirect, render_template, request, url_for, session
import psycopg2
from werkzeug.security import generate_password_hash, check_password_hash
import pandas as pd


# Initialize the Flask application
app = Flask(__name__)
app.secret_key = "secret"


DATABASE_CONFIG = {
   "dbname": "companydb",
   "user": "postgres",
   "password": "password",
   "host": "localhost",
   "port": 5432
}


def get_db_connection():
   conn = psycopg2.connect( **DATABASE_CONFIG )
   return conn


# Route for login page
@app.route( "/", methods=["GET", "POST"] )
@app.route( "/login", methods=["GET", "POST"] )
def login():
   if request.method == "POST":
      username = request.form["username"]
      password = request.form["password"]

      if not username or not password:
         flash( "Username and password are required!", "error" )

      else:
         conn = get_db_connection()
         cursor = conn.cursor()

         # Check if the username exists
         cursor.execute(
            "SELECT PASSWORD_HASH, ROLE FROM App_User WHERE USERNAME = %s",
            (username,)
         )
         existing_user = cursor.fetchone()          

         if not existing_user:
            flash( "Username does not exist!", "error" )

         else:
            password_hash = existing_user[0]

            # Check if the password is valid ("un-hash" it)
            if check_password_hash( password_hash, password ):
               session["user_role"] = existing_user[1]
               return redirect( url_for( "employees" ) )
            else:
               flash( "Password is not valid!", "error" )
      
   return render_template( "login.html" )


@app.route( "/register", methods=["GET", "POST"] )
def register():
   if request.method == "POST":
      username = request.form["username"]
      password = request.form["password"]
      role     = "viewer"

      if not username or not password or not role:
         flash( "Username, password and role are required!", "error" )

      else:
         conn = get_db_connection()
         cursor = conn.cursor()

         # Check if the username already exists
         cursor.execute(
            "SELECT PASSWORD_HASH, ROLE FROM App_User WHERE USERNAME = %s",
            (username,)
         )
         existing_user = cursor.fetchone()

         if existing_user:
            flash( "Username already exists!", "error" )

         else:
            # Hash the password
            password_hash = generate_password_hash( password )
            # Add the user
            cursor.execute( """INSERT INTO App_User (USERNAME, PASSWORD_HASH, ROLE)
                                             VALUES (%s, %s, %s);""", (username, password_hash, role) )
            conn.commit()
            cursor.close()
            conn.close()

            return render_template( "login.html" )

   return render_template( "register.html" )


# Route for home/employees page
@app.route( "/home" )
def employees():
	if session["user_role"] is None:
		flash( "User not logged in!", "error" )
		return render_template( "login.html" )
	
	conn = get_db_connection()
	cursor = conn.cursor()

	# Get the employee information
	cursor.execute( """
		SELECT
			e.Fname,
			e.Minit,
			e.Lname,
			COALESCE(dept.Dname, 'N/A'),
			COUNT(DISTINCT d.Dependent_name) AS Num_Dependents,
			COUNT(DISTINCT w.Pno) AS Num_Projects,
			SUM(w.Hours) AS Hours
		FROM Employee e
		LEFT JOIN Dependent d
			ON e.Ssn = d.Essn
		LEFT JOIN Works_On w
			ON e.Ssn = w.Essn
		LEFT JOIN Department dept
			ON e.Dno = dept.Dnumber
		GROUP BY
			e.Fname,
			e.Minit,
			e.Lname,
			dept.Dname
		ORDER BY
			e.Lname,
			e.Fname;
	""" )

	employees = cursor.fetchall()
	departments = sorted( set( row[3] for row in employees if row[3] != "N/A" ) )

	return render_template( "home.html", employees=employees, departments=departments )


# Route for projects page
@app.route( "/projects" )
def projects():
	if session["user_role"] == None:
		flash( "User not logged in!", "error" )
		return render_template( "login.html" )
	
	conn = get_db_connection()
	cursor = conn.cursor()
   # Get the project
	cursor.execute( """
		SELECT
			p.Pname,
			p.Pnumber,
			d.Dname,
			COUNT(w.Essn) as Headcount,
			SUM(w.Hours) as Hours
		FROM
			Project p
		LEFT JOIN Department d
			ON p.Dnum = d.Dnumber
		LEFT JOIN Works_On w
			ON w.Pno = p.Pnumber
		GROUP BY
			p.Pname, p.Pnumber, d.Dname
		ORDER BY
			p.Pname;
	""")
	projects = cursor.fetchall()

	return render_template( "projects.html", projects=projects )


# Route for individual project page
@app.route( "/projects/<int:pno>" )
def project_details( pno ):
	user_role = session["user_role"]
	if user_role == None:
		flash( "User not logged in!", "error" )
		return render_template( "login.html" )

	conn = get_db_connection()
	cursor = conn.cursor()

	# Get the project name
	cursor.execute( """
		SELECT
			p.Pname
		FROM Project p
		WHERE p.Pnumber = %s;
   """, (pno,) )
	project_name = cursor.fetchone()[0]
	project = [pno, project_name]

   # Get the employees who work on the project, and the total hours they work on it
	cursor.execute( """ 
		SELECT
			e.Fname,
			e.Minit,
			e.Lname,
			SUM(w.Hours) as Hours
		FROM Project p
		LEFT JOIN Works_On w
			ON p.Pnumber = w.Pno
		LEFT JOIN Employee e
			ON e.Ssn = w.Essn
		WHERE p.Pnumber = %s
		GROUP BY
			e.Fname, e.Minit, e.Lname, Hours
		ORDER BY
			e.Lname, e.Fname;
	""", (pno,) )

	workers = cursor.fetchall()

	# Get the list of employees for the upsert, if the user is an admin (can upsert)
	if user_role == "admin":
		cursor.execute( """  
			SELECT
				e.Ssn,
				e.Fname,
				e.Minit,
				e.Lname
			FROM
				Employee e
			ORDER BY
				e.Lname, e.Fname;
		""" )
		employees = cursor.fetchall()
	else:
		employees = None

	return render_template( "project.html", project=project, workers=workers, employees=employees, user_role=user_role )


# Route for upserting--adding employee hours to an existing project
@app.route( "/upsert", methods=["POST"] )
def upsert():
	# Ensure that the user is an admin (can insert)
	user_role = session["user_role"]
	if user_role == None:
		flash( "User not logged in!", "error" )
		return render_template( "login.html" )
	elif user_role != "admin":
		flash( "User does not have authority to upsert!", "error" )
		return redirect( request.referrer )

	ssn = request.form["ssn"]
	hoursAsString = request.form["hours"]
	pno = request.form["pnumber"]

	# Error handling for ssn (if no employee is selected)
	if not ssn or ssn == 'N/A':
		flash( "No employee provided!", "error" )
		return redirect( request.referrer )

	# Error handling for the number of hours
	try:
		hours = float( hoursAsString )
		if hours <= 0:
			raise ValueError( "Hours must be positive" )
	except ( ValueError, TypeError ):
		flash( "Hours must be a positive number!", "error" )
		return redirect( request.referrer )
	
	# Insert the hours
	conn = get_db_connection()
	cursor = conn.cursor()
	cursor.execute( """ 
		INSERT INTO Works_On 
		(Essn, Pno, Hours) VALUES (%s, %s, %s) 
		ON CONFLICT (Essn, Pno) 
		DO UPDATE SET Hours = Works_On.Hours + EXCLUDED.Hours; 
	""", (ssn, pno, hours) )

	conn.commit()
	cursor.close()
	conn.close()
	
	# Refresh the page
	return redirect( request.referrer )


# Employee management page--contains functionality for CRUD operations
@app.route( "/employee-management" )
@app.route( "/employees-crud" )
def employees_crud():
	user_role = session["user_role"]
	if user_role == None:
		flash( "User not logged in!", "error" )
		return render_template( "login.html" )
   
	conn = get_db_connection()
	cur = conn.cursor()

	# Get all employees
	cur.execute( """
      SELECT
         e.Fname,
         e.Minit,
         e.Lname,
         e.Ssn,
         e.Address,
         e.Sex,
         e.Salary,
         e.Dno
      FROM Employee e
      ORDER BY e.Lname, e.Fname;
   """ )
	employees = cur.fetchall()

	cur.close()
	conn.close()

	return render_template( "employee-management.html", employees=employees, user_role=user_role )


@app.route( "/employee/add", methods=["GET", "POST"] )
def add_employee():
	# Ensure that the user is an admin (can insert)
	user_role = session["user_role"]
	if user_role == None:
		flash( "User not logged in!", "error" )
		return render_template( "login.html" )
	elif user_role != "admin":
		flash( "User does not have authority to insert employees!", "error" )
		return redirect( request.referrer )

	if request.method == "POST":
		fname   = request.form.get( "fname" )
		minit   = request.form.get( "minit" )
		lname   = request.form.get( "lname" )
		ssn     = request.form.get( "ssn" )
		address = request.form.get( "address" )
		sex     = request.form.get( "sex" )
		salary  = request.form.get( "salary" )
		dno     = request.form.get( "dno" )  	# department number

		# Basic validation
		if not all( [fname, minit, lname, ssn, address, sex, salary, dno] ):
			flash( "All fields are required.", "error" )
			return redirect( url_for( "add_employee" ) )
		
		try:
			salary = float( salary )
			if salary <= 0:
				raise ValueError( "Salary must be positive" )
		except ( ValueError, TypeError ):
			flash( "Salary must be a positive number!", "error" )
			return redirect( request.referrer )

		conn = get_db_connection()
		cur = conn.cursor()

		try:
			cur.execute( """
				INSERT INTO Employee
				(Fname, Minit, Lname, Ssn, Address, Sex, Salary, Dno)
				VALUES (%s, %s, %s, %s, %s, %s, %s, %s);
			""", (fname, minit, lname, ssn, address, sex, salary, dno) )

			conn.commit()
			flash( "Employee added successfully.", "success" )
			return redirect( url_for( "employees_crud" ) )

		except psycopg2.IntegrityError as e:
			conn.rollback()
			# Duplicate SSN or invalid Dno
			flash( f"Could not add employee: {e}", "error" )
			return redirect( url_for( "add_employee" ) )

		finally:
			cur.close()
			conn.close()

	# GET – show empty form
	return render_template( "add-employee.html" )


# Route for editing an employee's address, salary, and department
@app.route( "/employees/<ssn>/edit", methods=["POST"] )
def edit_employee( ssn ):
	# Ensure that the user is an admin (can edit)
	user_role = session["user_role"]
	if user_role == None:
		flash( "User not logged in!", "error" )
		return render_template( "login.html" )
	elif user_role != "admin":
		flash( "User does not have authority to edit employee information!", "error" )
		return redirect( request.referrer )

	address = request.form.get( "address" )
	salary  = request.form.get( "salary" )
	dno     = request.form.get( "dno" )

	try:
		salary = float( salary )
		if salary <= 0:
			raise ValueError( "Salary must be positive" )
	except ( ValueError, TypeError ):
		flash( "Salary must be a positive number!", "error" )
		return redirect( request.referrer )

	if not address or not salary or not dno:
		flash( "Could not update employee. One or more fields are empty.", "error" )
		return redirect( request.referrer )

	conn = get_db_connection()
	cur = conn.cursor()

	try:
		cur.execute( """
			UPDATE Employee
			SET Address = %s,
				Salary = %s,
				Dno = %s
			WHERE Ssn = %s;
		""", (address, salary, dno, ssn) )

		conn.commit()

		flash( "Employee updated.", "success" )
		return redirect( url_for( "employees_crud" ) )

	except psycopg2.IntegrityError as e:
		conn.rollback()
		flash( "Could not update employee. Check department.", "error" )
		return redirect( request.referrer )


# Route for deleteing an employee
@app.route( "/employees/<ssn>/delete", methods=["POST"] )
def delete_employee( ssn ):
	# Ensure that the user is an admin (can delete)
	user_role = session["user_role"]
	if user_role == None:
		flash( "User not logged in!", "error" )
		return render_template( "login.html" )
	elif user_role != "admin":
		flash( "User does not have authority to delete employees!", "error" )
		return redirect( request.referrer )

	conn = get_db_connection()
	cur = conn.cursor()

	try:
		cur.execute( """
			DELETE FROM Employee
			WHERE Ssn = %s;
		""", (ssn,) )

		conn.commit()

		flash( "Employee deleted.", "success" )

	except psycopg2.IntegrityError:
		conn.rollback()
		flash(
			"Cannot delete employee: they are still assigned to projects, "
			"have dependents, or are a manager.",
			"error"
		)

	finally:
		cur.close()
		conn.close()

	return redirect( url_for( "employees_crud" ) )


# Route for displaying managers
@app.route( "/managers" )
def managers():
	if session["user_role"] is None:
		flash( "User not logged in!", "error" )
		return render_template( "login.html" )

	conn = get_db_connection()
	cursor = conn.cursor()

	# A6 query: department name/number, manager name, employee count, total hours
	cursor.execute( """
		SELECT
			d.Dname,
			d.Dnumber,
			m.Fname,
			m.Minit,
			m.Lname,
			COUNT(DISTINCT e.Ssn)		AS employee_count,
			COALESCE(SUM(w.Hours), 0)	AS total_hours
		FROM Department d
		LEFT JOIN Employee m
			ON d.Mgr_ssn = m.Ssn		-- manager (may be NULL)
		LEFT JOIN Employee e
			ON d.Dnumber = e.Dno		-- employees in department
		LEFT JOIN Works_On w
			ON e.Ssn = w.Essn			-- hours on projects
		GROUP BY
			d.Dname,
			d.Dnumber,
			m.Fname,
			m.Minit,
			m.Lname
		ORDER BY
			d.Dnumber;
	""" )

	managers = cursor.fetchall()

	cursor.close()
	conn.close()

	return render_template( "managers.html", managers=managers )


# Route for inserting employees via an Excel sheet
@app.route( "/employees/import", methods=["POST"] )
def import_employees():
	# Ensure that the user is an admin (can insert employees)
	user_role = session["user_role"]
	if user_role == None:
		flash( "User not logged in!", "error" )
		return render_template( "login.html" )
	elif user_role != "admin":
		flash( "User does not have authority to insert employees!", "error" )
		return redirect( request.referrer )
	
	# Check if there exists and Excel file
	file = request.files["excel_file"]
	if not file:
		flash( "No Excel file uploaded!", "error" )
		return redirect( request.referrer )
	
	try:  
		df = pd.read_excel( file, dtype={"Ssn": str} )
		# remove real NaNs
		df = df.dropna( how='all' )
		df = df[~df.eq("nan").all(axis=1)]

		# Expected columns
		required_columns = {"Fname", "Minit", "Lname", "Ssn", "Address", "Sex", "Salary", "Dno"}

		if not required_columns.issubset( df.columns ):
			flash( "Excel missing required headers!", "error" )
			return redirect( request.referrer )

		# Iterate over each row and check for invalid values
		for idx, row in df.iterrows():
			for col in required_columns:
				val = row[col]
				if val is None or str( val ).strip().lower() == "nan" or str( val ).strip() == "":
					raise ValueError( f"Invalid data in row {idx}: column '{col}' is empty or 'nan'" )

		conn = get_db_connection()
		cur = conn.cursor()

		try:
			for _, row in df.iterrows():
				print( row["Fname"],
						row["Minit"],
						row["Lname"],
						row["Ssn"],
						row["Address"],
						row["Sex"],
						row["Salary"],
						row["Dno"] )
				cur.execute( """
					INSERT INTO Employee
					(Fname, Minit, Lname, Ssn, Address, Sex, Salary, Dno)
					VALUES (%s, %s, %s, %s, %s, %s, %s, %s);
				""", (
						row["Fname"],
						row["Minit"],
						row["Lname"],
						row["Ssn"],
						row["Address"],
						row["Sex"],
						row["Salary"],
						row["Dno"] 
					) )
				
		except Exception as e:
			flash( f"Import failed: {e}", "error" )
			return redirect( request.referrer )
		
		conn.commit()
		cur.close()
		conn.close()
		flash( "Employees imported!", "success" )
	
	except Exception as e:
		flash( f"Import failed: {e}", "error" )
		return redirect( request.referrer )


	return redirect( url_for( "employees_crud" ) )


# Route for logout
@app.route( "/logout", methods=["POST"] )
def logout():
   session["user_role"] = None
   return render_template( "login.html" )


if __name__ == "__main__":
	app.run( debug=True, port=5000 )