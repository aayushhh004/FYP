
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import matplotlib
matplotlib.use("Agg")

from sklearn.preprocessing import OneHotEncoder

from sklearn.model_selection import train_test_split
from sklearn.linear_model import LinearRegression
from sklearn.metrics import(
    mean_squared_error,
    mean_absolute_error,
    r2_score
)

df= pd.read_csv("employee_burnout.csv")

print(df.head())





null_counts = df.isnull().sum()
print(null_counts[null_counts > 0])
rows_with_null = df.isnull().any(axis=1).sum()
print(f"\nRows with at least one missing value : {rows_with_null}")




duplicates = df.duplicated()

if duplicates.any():
    print(f"\n duplicate rows: {duplicates.sum()}")

else :
    print("No duplicate rows found")



# DROP NULL BURN RATES

df = df.dropna(subset=["Burn Rate"])


null_counts = df.isnull().sum()
print(null_counts[null_counts > 0])
rows_with_null = df.isnull().any(axis=1).sum()
print(f"\nRows with at least one missing value : {rows_with_null}")



print(df.head())

df.info()


# SPLIT DATAFRAME TO NUMERIC AND CATEGORICAL


numeric_cols = [
    "Designation"
]

categorical_cols =[
    "Gender",
    "Company Type",
    "WFH Setup Available"

]

remaining_cols =[
    "Resource Allocation",
    "Mental Fatigue Score",
    "Burn Rate"
]


categorical_df = df[categorical_cols].copy()
numeric_df = df[numeric_cols].copy()
remaining_df = df[remaining_cols].copy()


print("\n\n")
for col in categorical_df.columns:
    print(f"\n---{col}---")
    print(categorical_df[col].value_counts(dropna=False))


# ONE HOT ENCODING

encoder = OneHotEncoder(
    sparse_output=False,
    handle_unknown="ignore"
)

encoded_array = encoder.fit_transform(categorical_df)

encoded_df = pd.DataFrame(
    encoded_array,
    columns=encoder.get_feature_names_out(categorical_cols),
    index=df.index
)

print(encoded_df.head())



# CREATING FEATURE AND TARGET


processed_df = pd.concat(
    [encoded_df, numeric_df, remaining_df],
    axis=1
)

print(processed_df.head())


processed_df.to_csv("employee_burn_clean.csv", index= False)


