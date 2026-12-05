
# CareerPath AI – Resume-Based Career Recommendation System

CareerPath AI is a web-based career recommendation system that analyzes users' resumes, extracts technical skills, and recommends suitable IT career paths based on skill matching.

## Features

- User Registration and Login
- Secure Password Hashing using bcrypt
- PDF Resume Upload
- Resume Text Extraction using PyMuPDF
- Automatic Technical Skill Extraction
- Career Recommendations based on Skill Matching
- Top 3 Career Recommendations with Match Percentage
- Matching and Missing Skills Display
- Related Job Roles
- Job Search Links for LinkedIn, Naukri and Indeed
- MySQL Database Integration

## Technology Stack

| Component | Technology |
|---|---|
| Frontend | HTML, CSS, Bootstrap |
| Backend | Python, Flask |
| Database | MySQL |
| Database Connectivity | PyMySQL |
| Resume Parsing | PyMuPDF |
| Password Security | bcrypt |
| Skill Matching | Python, Rule-Based Matching |

## How It Works

1. User creates an account and logs in.
2. User uploads a PDF resume.
3. The system extracts text from the resume.
4. Technical skills are identified using keyword matching.
5. Extracted skills are compared with the career dataset.
6. Career match percentages are calculated.
7. The top 3 career recommendations are displayed.
8. Users can explore related job roles through external job platforms.

## Project Structure

```text
CareerPath-AI/
│
├── app.py
├── requirements.txt
├── .env.example
├── .gitignore
│
├── data/
│   └── career_data.csv
│
├── static/
│   └── icons/
│
├── templates/
│   ├── login.html
│   ├── register.html
│   ├── dashboard.html
│   ├── upload_resume.html
│   ├── recommendations.html
│   └── jobs.html
│
└── Screenshots/
    ├── login.png
    ├── register.png
    ├── dashboard.png
    ├── resume-upload.png
    ├── career-recommendations.png
    └── job-opportunities.png
```

## Installation and Setup

### 1. Clone the repository

```bash
git clone YOUR_GITHUB_REPOSITORY_URL
cd CareerPath-AI
```

### 2. Create a virtual environment

```bash
python -m venv venv
```

### 3. Activate the environment

Windows:

```bash
venv\Scripts\activate
```

### 4. Install dependencies

```bash
pip install -r requirements.txt
```

### 5. Configure environment variables

Create a `.env` file using `.env.example` as a reference.

Add your MySQL database credentials and Flask secret key.

### 6. Configure MySQL

Create a MySQL database named `careerpath_db`.

Create the required `users` and `resumes` tables according to the application's database schema.

### 7. Run the application

```bash
python app.py
```

Open `http://127.0.0.1:5000` in your browser.

## Future Enhancements

- Improve skill extraction and recommendation accuracy.
- Add more career profiles and learning resources.
- Integrate live job search functionality.
- Enhance resume analysis with advanced NLP techniques.

## Author

Prachi Bangar

MCA Student | Aspiring Data Analyst & IT Professional
