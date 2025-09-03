from fastapi import FastAPI, Response, HTTPException, Depends
from fastapi.responses import JSONResponse
import requests
import pandas as pd
from typing import Any, List, Dict
import os
import argparse

app = FastAPI()

api_url = 'https://data.cms.gov/data-api/v1/dataset/c8ea3f8e-3a09-4fea-86f2-8902fb4b0920/data' # api url of cms dataset
app.state.df = None # makes df persist as long as app is active

@app.get('/')
def test():
    return {'message': 'Test passed!'}


def fetch_dataset(url: str):
    try:
        r = requests.get(url, timeout = 15) # synchronous request to api
        r.raise_for_status()
        return r.json()
    except requests.RequestException as e:
        raise HTTPException(status_code = 502, detail = f'Could not fetch {e}')
    except ValueError as e:
        raise HTTPException(status_code = 502, detail = f'Response is not JSON: {e}')

@app.get('/dataset')
def get_dataset():
    dataset = fetch_dataset(api_url)

    # check if dataset is a dict or else (list for example)
    if isinstance(dataset, dict) and 'data' in dataset: 
        records = dataset['data']
    else:
        records = dataset
    
    if not isinstance(records, list):
        raise HTTPException(status_code = 400, detail = 'Expected a list of objects to make a table')
    
    df = pd.DataFrame(records)
    app.state.df = df
    
    return JSONResponse({
        'ok': True,
        'rows': int(len(df)),
        'columns': list(df.columns),
        'sample': df.head(3).to_dict(orient = 'records')
    })

def get_df():
    if app.state.df is None:
        raise HTTPException(status_code = 400, detail = 'Expected a list of objects to make a table')
    return app.state.df

# can use Depends to reuse functionality across the app
@app.get('/head')
def df_head(n: int = 5, df: pd.DataFrame = Depends(get_df)):
    return df.head(n).to_dict(orient = 'records')

def get_dataframe(df: pd.DataFrame):
    print(df.shape)
    print('hello')

def get_dataset_cli(dataset: Any):
    if isinstance(dataset, dict) and 'data' in dataset: 
        records = dataset['data']
    else:
        records = dataset
    
    if not isinstance(records, list):
        raise RuntimeError('Expected a list of objects to make a table')
    return records

def build_df() -> pd.DataFrame:
    dataset = fetch_dataset(api_url)
    records = get_dataset_cli(dataset)
    return pd.DataFrame(records)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description = 'print to terminal')
    parser.add_argument('--eda', action = 'store_true', help = 'fetch data and print to terminal')
    args = parser.parse_args()

    if args.eda:
        df = build_df()
        get_dataframe(df)
