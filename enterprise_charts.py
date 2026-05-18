import pandas as pd; 
df=pd.read_excel('c:/Users/kiril/Desktop/apparelstorenew/ex/Специализация_import.xlsx'); 
print('=== СПЕЦИАЛИЗАЦИЯ ==='); 
print(df.columns.tolist()); 
print(df.head(15).to_string()); print(f'Rows: {len(df)}') 