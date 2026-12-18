# PSEB: My Assignments

Course workspace. Graded assignments are kept apart from in-class labs: `assignments/` holds assignments
that live here, and `classwork/` holds the in-class labs. Assignment 1 was submitted as its own standalone repo.

The teacher's course material is cloned separately into `ned-ai-bootcamp/` and is not part of this repo.

## Assignments

| # | Project | Where | Live app |
|---|---------|--------|----------|
| 1 | Mini Ticket Tracker (FastAPI + SQLite + Streamlit) | [own repo: assignment-1-ticket-tracker](https://github.com/FarhanRajputFelix/assignment-1-ticket-tracker) | deploy from the new repo, see its README (replace link once redeployed) |
| 2 | Smart Phone Finder (pandas + NumPy + Streamlit) | [assignments/assignment-2-phone-finder](assignments/assignment-2-phone-finder) | https://phonefindersee.streamlit.app/ |

## Class work (in-class labs)

| Lab | Folder |
|-----|--------|
| Week 2 Day 1, Class 2: Food Delivery Orders Cleaner | [classwork/week2-day1-class2-orders-cleaner](classwork/week2-day1-class2-orders-cleaner) |
| Week 2 Day 1, Class 3: YouTube Trending EDA | [classwork/week2-day1-class3-youtube-eda](classwork/week2-day1-class3-youtube-eda) |
| Week 2 Day 2, Class 4: Store SQL & ETL Pipeline | [classwork/week2-day2-class4-store-etl](classwork/week2-day2-class4-store-etl) |
| Week 2 Day 2, Class 5: NextWatch Sprint (ETL + SQL + recommender dashboard) | [classwork/week2-day2-class5-nextwatch](classwork/week2-day2-class5-nextwatch) |

## Adding the next assignment

Create `assignments/assignment-N-name/` (graded work, or a separate repo if it is submitted standalone) or `classwork/<week-day-class-name>/` (in-class labs) with a `README.md`, `requirements.txt` and the Streamlit app.
Use plain folder names (no spaces or commas) so Streamlit Cloud can install requirements.
Then add a row to the table above.
