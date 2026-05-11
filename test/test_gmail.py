import sys, os
sys.path.insert(0, os.getcwd())
from dotenv import load_dotenv
load_dotenv()
from workflows.resume_screening_workflows.workflow import run_resume_screening

result = run_resume_screening(
    source='gmail',
    job_id='699a327fc21d24ae8f072881'   # paste your actual job ID here
)
print('Sender Email:', result.get('sender_email'))
print('File Name:', result.get('file_name'))
print('Candidate ID:', result.get('candidate_id'))
print('Status:', result.get('status'))
print('Score:', result.get('final_score'))