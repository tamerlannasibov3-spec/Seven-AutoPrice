
import streamlit as st
import pandas as pd

st.title("Seven AutoPrice")

if "products" not in st.session_state:
    st.session_state.products = []

st.header("Yeni məhsul əlavə et")

name = st.text_input("Məhsulun adı")
my_price = st.number_input("Hazırkı qiymət", min_value=0.0, value=10.0)
min_price = st.number_input("Minimum qiymət", min_value=0.0, value=5.0)
competitor = st.number_input("Rəqibin ən aşağı qiyməti", min_value=0.0, value=10.0)

if st.button("Məhsulu əlavə et"):
    if name.strip():
        suggested = round(competitor - 0.01, 2)
        final_price = max(suggested, min_price)

st.session_state.products.append({
"Məhsul": name,
"Hazırkı qiymət": my_price,
"Minimum qiymət": min_price,
"Rəqib qiyməti": competitor,
"Təklif": final_price
})

st.success("Məhsul əlavə edildi!")

st.header("Məhsullar")

if st.session_state.products:
    df = pd.DataFrame(st.session_state.products)
st.dataframe(df, use_container_width=True)

csv = df.to_csv(index=False).encode("utf-8-sig")

if st.session_state.products:
    df = pd.DataFrame(st.session_state.products)
st.dataframe(df, use_container_width=True)
csv = df.to_csv(index=False).encode("utf-8-sig")
st.download_button("Məhsulları CSV yüklə", data=csv, file_name="seven_products.csv", mime="text/csv")
else:
st.info("Hələ məhsul əlavə edilməyib.")
    st.info("Hələ məhsul əlavə edilməyib.")

