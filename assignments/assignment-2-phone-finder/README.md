# Smart Phone Finder (Assignment 2)

Pick a phone you like and the app ranks the closest alternatives by price, RAM, storage,
battery and camera using NumPy cosine similarity. pandas handles loading, cleaning and filtering.

## Live App

https://phonefindersee.streamlit.app/

## Features

- Closest matches with match score, filters (budget, brand, minimum RAM) and sorting
- Head-to-head comparison with your pick
- Searchable catalog and a data-quality report
- Optional upload of your own phones CSV

## Files

- `app.py`: Streamlit UI
- `phone_finder.py`: loading, cleaning and similarity logic (no Streamlit, easy to test)
- `test_phone_finder.py`: pytest tests
- `data/phones_raw.csv`, `data/brands.json`: the catalog

## Run locally

```bash
pip install -r requirements.txt
streamlit run app.py
```

## Run tests

```bash
pip install pytest
pytest -v
```

## Deploy

Streamlit Community Cloud: repository `FarhanRajputFelix/PSEB`, branch `main`,
main file path `assignments/assignment-2-phone-finder/app.py`.
