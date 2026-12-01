import streamlit as st
import pandas as pd

st.set_page_config(page_title="Seven AutoPrice", page_icon="💰")
st.title("Seven AutoPrice")
st.caption("Rəqib qiymətinə əsasən qiymət təklifi — əl ilə daxil edilən məlumatlar.")

if "products" not in st.session_state:
    st.session_state.products = []

with st.form("product_form"):
    name = st.text_input("Məhsulun adı")
    current = st.number_input("Hazırkı satış qiyməti (AZN)", min_value=0.0, value=10.00, step=0.01)
    minimum = st.number_input("Minimum icazə verilən qiymət (AZN)", min_value=0.0, value=5.00, step=0.01)
    competitor = st.number_input("Ən aşağı rəqib qiyməti (AZN)", min_value=0.0, value=10.00, step=0.01)
    submitted = st.form_submit_button("Məhsulu əlavə et")

if submitted:
    if not name.strip():
        st.warning("Məhsulun adını daxil et.")
    elif minimum > current:
        st.warning("Minimum qiymət hazırkı qiymətdən yüksəkdir. Dəyərləri yoxla.")
    else:
        suggestion = max(round(competitor - 0.01, 2), minimum)
        st.session_state.products.append({
            "Məhsul": name.strip(),
            "Hazırkı qiymət (AZN)": round(current, 2),
            "Minimum (AZN)": round(minimum, 2),
            "Rəqib (AZN)": round(competitor, 2),
            "Təklif (AZN)": suggestion
        })
        st.success("Məhsul siyahıya əlavə olundu.")

st.header("Məhsullar")
if st.session_state.products:
    df = pd.DataFrame(st.session_state.products)
    st.dataframe(df, use_container_width=True)
    st.download_button("CSV faylını yüklə", df.to_csv(index=False).encode("utf-8-sig"),
                      "seven_products.csv", "text/csv")
    if st.button("Siyahını təmizlə"):
        st.session_state.products = []
        st.rerun()
else:
    st.info("Siyahı hələ boşdur.")

st.caption("Qiymət təklifləri avtomatik tətbiq edilmir; son qərarı əl ilə ver.")
