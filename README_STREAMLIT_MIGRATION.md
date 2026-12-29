# AI Study Gap Detector — Streamlit migration

## Files
- `streamlit_app.py`: Streamlit entrypoint.
- `app.py`, `models.py`, `ai_engine.py`, `lessons.py`: existing Flask/database and learning logic reused by the Streamlit UI.
- `requirements.txt`: use the updated dependencies below.

## Deploy
1. Keep the original `app.py` and supporting modules in the repository.
2. Add `streamlit_app.py` to the repository root.
3. Replace the repository's `requirements.txt` with the contents of `requirements_streamlit.txt` (or rename that file to `requirements.txt`).
4. In Streamlit Community Cloud, select `streamlit_app.py` as the Main file path.
5. Set Python to 3.12 in Advanced settings if available.
6. Deploy.

## Database note
The app reads `DATABASE_URL` from the environment in `app.py`. For persistent multi-user cloud storage, configure a hosted PostgreSQL database and set `DATABASE_URL` in Streamlit app Secrets. SQLite on Community Cloud may be ephemeral and is not suitable for durable production data.

## Important
This is a first-pass Streamlit UI migration based on the uploaded Python modules and the available HTML templates. Test all role workflows and configure persistent database storage before using it with real student records. The original Flask app remains available as a backup.
