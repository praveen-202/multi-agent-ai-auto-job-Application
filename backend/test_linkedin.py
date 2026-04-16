import json
from app import create_app
from app.models.user import User
from app.services.encryption_service import EncryptionService

app = create_app('development')
with app.app_context():
    user = User.query.filter_by(email='kumarpraveen7604@gmail.com').first()
    print(f'target_job_title: {user.target_job_title}')
    print(f'target_location: {user.target_location}')

    linkedin_cookies = []
    if user.linkedin_state_encrypted and user.linkedin_state_iv:
        enc = EncryptionService(app.config.get('FERNET_KEY', ''))
        plaintext = enc.decrypt(user.linkedin_state_encrypted, user.linkedin_state_iv)
        state = json.loads(plaintext)
        linkedin_cookies = state.get('cookies', [])
        print(f'Loaded {len(linkedin_cookies)} cookies')

    from app.agents.scout_agent import ScoutAgent
    agent = ScoutAgent(
        user=user,
        groq_api_key=app.config.get('GROQ_API_KEY', ''),
        resume_text='',
        linkedin_cookies=linkedin_cookies,
    )
    jobs = agent.search_linkedin()
    print(f'Found {len(jobs)} jobs')
    for j in jobs[:5]:
        print(f"  - {j['job_title']} @ {j['company']}")
