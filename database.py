import pandas as pd
from sqlalchemy import create_engine

def save_to_db(orders, partners, assignments, db_path='sqlite:///outputs/assignments.db'):
    engine = create_engine(db_path)
    orders.to_sql('orders', engine, if_exists='replace', index=False)
    partners.to_sql('partners', engine, if_exists='replace', index=False)
    assignments.to_sql('assignments', engine, if_exists='replace', index=False)

def load_from_db(db_path='sqlite:///outputs/assignments.db'):
    engine = create_engine(db_path)
    orders = pd.read_sql('orders', engine)
    partners = pd.read_sql('partners', engine)
    assignments = pd.read_sql('assignments', engine)
    return orders, partners, assignments 