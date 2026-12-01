import streamlit as st
import pandas as pd

st.set_page_config(page_title="Seven AutoPrice", page_icon="🟢", layout="wide")

st.title("🟢 Seven AutoPrice")
st.subheader("Seven mağazası üçün qiymət idarəetmə paneli")

st.info("Seven AutoPrice — məhsulların və minimum qiymətlərin idarə olunması.")

if "products" not in st.session_state:
    st.session_state.products = pd.DataFrame(
    columns=["Məhsul", "Link", "Minimum qiymət", "Hazırkı qiymət"]
   )

st.sidebar.title("Seven")
menu = st.sidebar.radio(
"Bölmə seç:",
["Məhsullar", "Qiymət idarəetməsi", "Minimum qiymətlər"]
)

if menu == "Məhsullar":
st.header("Məhsul əlavə et")

name = st.text_input("Məhsulun adı")
link = st.text_input("Birmarket məhsul linki")
minimum = st.number_input("Minimum qiymət (AZN)", min_value=0.0, step=0.01)
current = st.number_input("Hazırkı satış qiyməti (AZN)", min_value=0.0, step=0.01)

if st.button("Məhsulu əlavə et"):
new_row = pd.DataFrame([{
"Məhsul": name,
"Link": link,
"Minimum qiymət": minimum,
"Hazırkı qiymət": current
}])

st.session_state.products = pd.concat(
[st.session_state.products, new_row],
ignore_index=True
)
st.success("Məhsul əlavə edildi!")

st.dataframe(st.session_state.products, use_container_width=True)

elif menu == "Qiymət idarəetməsi":
st.header("Qiymət idarəetməsi")
st.write("Məhsulların qiymət məlumatlarını burada izləyə bilərsiniz.")
st.dataframe(st.session_state.products, use_container_width=True)

elif menu == "Minimum qiymətlər":
st.header("Minimum qiymətlər")
st.write("Məhsullar üzrə təyin edilmiş minimum qiymətlər.")

if not st.session_state.products.empty:
st.dataframe(
st.session_state.products[["Məhsul", "Minimum qiymət"]],
use_container_width=True
)
else:
st.warning("Hələ məhsul əlavə edilməyib.")

st.caption("Seven AutoPrice | Seven mağazası")
