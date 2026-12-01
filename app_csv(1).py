import streamlit as st
import pandas as pd

st.set_page_config(page_title="Seven AutoPrice", page_icon="💰")
st.title("Seven AutoPrice")
st.caption("Qiymət təklifləri əl ilə daxil edilən məlumatlara əsaslanır; avtomatik tətbiq edilmir.")

if "products" not in st.session_state:
    st.session_state.products = []

st.header("CSV-dən toplu yükləmə")
st.write("CSV faylında bu sütunlar olmalıdır: Məhsul, Hazırkı qiymət, Minimum, Rəqib")
template = pd.DataFrame([
    {"Məhsul": "Samsung adapter", "Hazırkı qiymət": 10.00, "Minimum": 8.00, "Rəqib": 9.00},
    {"Məhsul": "USB kabel", "Hazırkı qiymət": 6.00, "Minimum": 4.00, "Rəqib": 5.00},
])
st.download_button("CSV nümunəsini yüklə", template.to_csv(index=False).encode("utf-8-sig"), "seven_template.csv", "text/csv")

uploaded = st.file_uploader("Məhsul CSV faylını seç", type=["csv"])
if uploaded is not None:
    try:
        incoming = pd.read_csv(uploaded)
        required = ["Məhsul", "Hazırkı qiymət", "Minimum", "Rəqib"]
        if not all(col in incoming.columns for col in required):
            st.error("CSV sütunları düzgün deyil. Nümunə CSV-ni yükləyib ona uyğun doldur.")
        else:
            incoming = incoming[required].copy()
            incoming["Təklif"] = incoming.apply(lambda row: max(round(float(row["Rəqib"]) - 0.01, 2), float(row["Minimum"])), axis=1)
            st.subheader("Yüklənəcək məhsulların ön baxışı")
            st.dataframe(incoming, use_container_width=True)
            if st.button("CSV məhsullarını siyahıya əlavə et"):
                st.session_state.products.extend(incoming.to_dict(orient="records"))
                st.success(f"{len(incoming)} məhsul siyahıya əlavə edildi.")
    except Exception:
        st.error("CSV oxunmadı. Faylın formatını yoxla.")

st.divider()
st.header("Əl ilə yeni məhsul")
with st.form("product_form"):
    name = st.text_input("Məhsulun adı")
    current = st.number_input("Hazırkı satış qiyməti (AZN)", min_value=0.0, value=10.00, step=0.01)
    minimum = st.number_input("Minimum qiymət (AZN)", min_value=0.0, value=5.00, step=0.01)
    competitor = st.number_input("Ən aşağı rəqib qiyməti (AZN)", min_value=0.0, value=10.00, step=0.01)
    submitted = st.form_submit_button("Məhsulu əlavə et")

if submitted:
    if not name.strip():
        st.warning("Məhsulun adını daxil et.")
    elif minimum > current:
        st.warning("Minimum qiymət hazırkı qiymətdən yüksəkdir. Dəyərləri yoxla.")
    else:
        suggestion = max(round(competitor - 0.01, 2), minimum)
        st.session_state.products.append({"Məhsul": name.strip(), "Hazırkı qiymət": round(current, 2), "Minimum": round(minimum, 2), "Rəqib": round(competitor, 2), "Təklif": suggestion})
        st.success("Məhsul siyahıya əlavə olundu.")

st.header("Məhsul siyahısı")
if st.session_state.products:
    df = pd.DataFrame(st.session_state.products)
    st.dataframe(df, use_container_width=True)
    st.download_button("Məhsul siyahısını CSV kimi yüklə", df.to_csv(index=False).encode("utf-8-sig"), "seven_products.csv", "text/csv")
    if st.button("Siyahını təmizlə"):
        st.session_state.products = []
        st.rerun()
else:
    st.info("Siyahı hələ boşdur.")
