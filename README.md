# CompanyDB

## Contributors

- Wesley Renaud,
- Nolan Van: dmojzes@uoguelph.ca,
- Daniel Mojzes: nvan@uoguelph.ca

## How to Run the Program

### 1. Install Database Software

- **PostgreSQL:** [https://www.postgresql.org/download/](https://www.postgresql.org/download/)

### 2. Create User (If Applicable)

```bash
# Connect to a template/universal database
psql -d template1
```

```sql
-- Create the "postgres" user
CREATE ROLE postgres WITH LOGIN PASSWORD 'password' SUPERUSER CREATEDB CREATEROLE;

-- If the user already exists, alter the password only
ALTER ROLE postgres WITH PASSWORD 'password';

-- Exist the psql terminal
\q
```

### 3. Create Database With Pre-Defined Scripts

```bash
createdb -U postgres companydb
psql -d companydb -f company_v3.02.sql
psql -d companydb -f team_setup.sql
```

### 4. Install openpyxl (for Excel import)

```bash
pip install openpyxl
```

### 5. Configure the Running Port and PostgreSQL credentials

- At the top of the ```app.py``` file, there exists a ```DATABASE_CONFIG``` variable. If necessary update the ```user``` and ```password``` fields---these fields will not have to be updated if you have/created the user listed above.
- You may also modify the ```port``` field if necessary.


### 6. Start Application

```bash
python3 app.py
```

Or

```bash
flask run -p 8080
```

- Navigate to http://127.0.0.1:8080


## Indexes

### Index 1.

```sql
CREATE INDEX idx_dependent_essn ON Dependent(Essn);
```

This index will improve the efficiency of any queries that work filter on the dependents table, based on a specific Essn. In
particular, the main page of the application, where the employees are displayed, requires the number of dependents for each
employee to be displayed, and this index will help speed up counting the number of dependents for each employee.

### Index 2.

```sql
CREATE INDEX idx_works_on_essn ON Works_On(Essn);
```

This index will improve the efficiency of queries that filter the Works_On table based on a certain Essn. The employees page
of the app requires the number of projects to be displayed for each employee, and the total hours worked by the employee, and
this index will help with that.


## Admin Login Information

 - Username: admin1, Password: password1
 - Username: admin2, Password: password2


## CSV Export

- The CSV export on the home page (the employees page with the aggregation of # of projects, dependents, and hours worked)
- The resulting .csv file copies the headers and table contents as they appear in the web app


## Excel Import

- The Excel import works on the employee-management (CRUD operations) table
- The import imports all of the values in the EMPLOYEE table, the same as the employee insert functionality
- The Excel file must have the following headers: Fname, Minit, Lname, Ssn, Address, Sex, Salary Dno, or it will not insert
- The import allows for failing rows--i.e. it will continue to try to insert all proceeding rows
- If any rows cannot be inserted, a list of failing Ssns will be returned via a Flash error message