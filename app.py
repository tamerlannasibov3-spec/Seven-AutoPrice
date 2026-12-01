
import streamlit as st
import pandas as pd

st.title("Seven AutoPrice")
st.write("Məhsulların qiymət idarəetmə paneli")

st.header("Yeni məhsul")

name = st.text_input("Məhsulun adı")
my_price = st.number_input("Hazırkı qiymət (AZN)", min_value=0.0, value=10.0)
min_price = st.number_input("Minimum qiymət (AZN)", min_value=0.0, value=5.0)
competitor = st.number_input("Ən aşağı rəqib qiyməti (AZN)", min_value=0.0, value=10.0)

suggested = round(competitor - 0.01, 2)
final_price = max(suggested, min_price)

st.subheader("Qiymət təklifi")
st.write("Rəqib qiyməti:", competitor)
st.write("Minimum qiymət:", min_price)
st.write("Təklif olunan qiymət:", final_price)

if final_price == min_price and suggested < min_price:
    st.warning("Minimum qiymət qorunub.")
else:
    st.success("Qiymət təklifi hesablandı.")

st.info("Bu panel qiymət təklif edir. Qiyməti mağazada avtomatik dəyişmir.")

