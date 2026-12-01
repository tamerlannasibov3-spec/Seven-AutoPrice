import streamlit as st
import pandas as pd

st.set_page_config(page_title="Seven AutoPrice", page_icon="💰")
st.title("Seven AutoPrice")

if "products" not in st.session_state:
    st.session_state.products = []

st.header("CSV-dən toplu məhsul yüklə")
st.write("CSV sütunları: Məhsul, Hazırkı qiymət (AZN), Minimum (AZN), Rəqib (AZN)")
template = pd.DataFrame([
    {"Məhsul": "Kabel", "Hazırkı qiymət (AZN)": 10.00, "Minimum (AZN)": 5.00, "Rəqib (AZN)": 10.00},
    {"Məhsul": "Powered k", "Hazırkı qiymət (AZN)": 48.00, "Minimum (AZN)": 39.00, "Rəqib (AZN)": 47.00},
])
st.download_button("CSV nümunəsini yüklə", template.to_csv(index=False).encode("utf-8-sig"),
                   "seven_template.csv", "text/csv")

uploaded = st.file_uploader("CSV faylını seç", type=["csv"], key="csv_upload")
if uploaded is not None:
    try:
        incoming = pd.read_csv(uploaded)
        # Accept both the template headers and the exported app headers.
        aliases = {
            "Məhsul": ["Məhsul", "Mehsul"],
            "Hazırkı qiymət (AZN)": ["Hazırkı qiymət (AZN)", "Hazırkı qiymət", "Hazırki qiymət (AZN)", "Hazırki qiymət"],
            "Minimum (AZN)": ["Minimum (AZN)", "Minimum", "Minimum icazə verilən qiymət (AZN)"],
            "Rəqib (AZN)": ["Rəqib (AZN)", "Rəqib", "Ən aşağı rəqib qiyməti (AZN)"],
        }
        chosen = {}
        for target, choices in aliases.items():
            match = next((c for c in choices if c in incoming.columns), None)
            if match is None:
                raise ValueError(f"'{target}' sütunu tapılmadı.")
            chosen[target] = match
        incoming = incoming[[chosen[k] for k in aliases]].copy()
        incoming.columns = list(aliases.keys())
        incoming["Təklif (AZN)"] = incoming.apply(
            lambda r: max(round(float(r["Rəqib (AZN)"]) - 0.01, 2), float(r["Minimum (AZN)"])), axis=1
        )
        st.subheader("Ön baxış")
        st.dataframe(incoming, use_container_width=True)
        if st.button("CSV məhsullarını siyahıya əlavə et", key="add_csv"):
            st.session_state.products.extend(incoming.to_dict(orient="records"))
            st.success(f"{len(incoming)} məhsul əlavə edildi.")
    except Exception as err:
        st.error(f"CSV oxunmadı: {err}")

st.divider()
st.header("Əl ilə məhsul əlavə et")
with st.form("manual_form"):
    name = st.text_input("Məhsulun adı")
    current = st.number_input("Hazırkı satış qiyməti (AZN)", min_value=0.0, value=10.00, step=0.01)
    minimum = st.number_input("Minimum icazə verilən qiymət (AZN)", min_value=0.0, value=5.00, step=0.01)
    competitor = st.number_input("Ən aşağı rəqib qiyməti (AZN)", min_value=0.0, value=10.00, step=0.01)
    submitted = st.form_submit_button("Məhsulu əlavə et")
if submitted:
    if not name.strip():
        st.warning("Məhsulun adını daxil et.")
    elif minimum > current:
        st.warning("Minimum qiymət hazırkı qiymətdən yüksəkdir.")
    else:
        suggestion = max(round(competitor - 0.01, 2), minimum)
        st.session_state.products.append({
            "Məhsul": name.strip(),
            "Hazırkı qiymət (AZN)": round(current, 2),
            "Minimum (AZN)": round(minimum, 2),
            "Rəqib (AZN)": round(competitor, 2),
            "Təklif (AZN)": suggestion
        })
        st.success("Məhsul əlavə olundu.")

st.header("Məhsullar")
if st.session_state.products:
    df = pd.DataFrame(st.session_state.products)
    st.dataframe(df, use_container_width=True)
    st.download_button("Məhsul siyahısını CSV yüklə", df.to_csv(index=False).encode("utf-8-sig"),
                      "seven_products.csv", "text/csv", key="export")
    if st.button("Siyahını təmizlə"):
        st.session_state.products = []
        st.rerun()
else:
    st.info("Siyahı hələ boşdur.")
st.caption("Qiymət təklifləri avtomatik tətbiq edilmir; son qərarı əl ilə ver.")

