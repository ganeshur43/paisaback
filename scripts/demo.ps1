python scripts/generate_data.py --seed 42 --rows 700
python scripts/replay_batch.py --seed 42
python -m streamlit run paisaback/dashboard/app.py
