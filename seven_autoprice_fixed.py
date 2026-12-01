import streamlit as st
import pandas as pd
import re

st.set_page_config(page_title="Seven AutoPrice", page_icon="💰")
st.title("Seven AutoPrice")

if "products" not in st.session_state:
    st.session_state.products = []

st.header("CSV-dən toplu məhsul yüklə")
st.write("CSV sütunları: Məhsul, Hazırkı qiymət (AZN), Minimum (AZN), Rəqib (AZN)")

template = pd.DataFrame([
    {"Məhsul": "Nümunə 1", "Hazırkı qiymət (AZN)": 10.00, "Minimum (AZN)": 5.00, "Rəqib (AZN)": 9.50},
    {"Məhsul": "Nümunə 2", "Hazırkı qiymət (AZN)": 48.00, "Minimum (AZN)": 39.00, "Rəqib (AZN)": 47.00},
])
st.download_button("CSV nümunəsini yüklə", template.to_csv(index=False).encode("utf-8-sig"), "seven_template.csv", "text/csv")

uploaded = st.file_uploader("CSV faylını seç", type=["csv"])

def normalize_header(s):
    s = str(s).strip().lower()
    s = s.replace("ə", "e").replace("ı", "i").replace("ö", "o").replace("ü", "u").replace("ş", "s").replace("ç", "c").replace("ğ", "g")
    s = re.sub(r"[^a-z0-9]+", "", s)
    return s

if uploaded is not None:
    try:
        raw = uploaded.getvalue()
        # Try common CSV separators and encodings
        incoming = None
        for sep in [None, ";", ",", "\t"]:
            try:
                temp_df = pd.read_csv(uploaded if sep is None else pd.io.common.BytesIO(raw), sep=sep, encoding="utf-8-sig", engine="python" if sep is None else "c")
                if len(temp_df.columns) > 1:
                    incoming = temp_df
                    break
            except Exception:
                pass
        if incoming is None:
            incoming = pd.read_csv(pd.io.common.BytesIO(raw), encoding="latin1")

        cols_norm = {normalize_header(c): c for c in incoming.columns}
        mappings = {
            "Məhsul": ["mehsul", "product", "productname", "ad"],
            "Hazırkı qiymət (AZN)": ["hazirkqiymetazn", "hazirkqiymet", "hazirkiqiymetazn", "hazirkiqiymet", "currentpriceazn", "currentprice", "price"],
            "Minimum (AZN)": ["minimumazn", "minimum", "minpriceazn", "minprice"],
            "Rəqib (AZN)": ["reqibazn", "reqib", "competitorazn", "competitorprice", "competitor"],
        }
        chosen = {}
        for target, aliases in mappings.items():
            match = next((cols_norm[a] for a in aliases if a in cols_norm), None)
            if match is None:
                raise ValueError("Sütun başlıqları tanınmadı. Faylda Məhsul, Hazırkı qiymət, Minimum və Rəqib sütunları olmalıdır.")
            chosen[target] = match

        incoming = incoming[[chosen[k] for k in mappings]].copy()
        incoming.columns = list(mappings.keys())
        for c in ["Hazırkı qiymət (AZN)", "Minimum (AZN)", "Rəqib (AZN)"]:
            incoming[c] = incoming[c].astype(str).str.replace(",", ".", regex=False)
            incoming[c] = pd.to_numeric(incoming[c], errors="coerce")
        incoming = incoming.dropna(subset=["Məhsul", "Hazırkı qiymət (AZN)", "Minimum (AZN)", "Rəqib (AZN)"])
        incoming["Təklif (AZN)"] = incoming.apply(lambda r: max(round(r["Rəqib (AZN)"] - 0.01, 2), r["Minimum (AZN)"]), axis=1)
        st.subheader("Ön baxış")
        st.dataframe(incoming, use_container_width=True)
        if st.button("CSV məhsullarını siyahıya əlavə et"):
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
        st.session_state.products.append({"Məhsul": name.strip(), "Hazırkı qiymət (AZN)": round(current, 2), "Minimum (AZN)": round(minimum, 2), "Rəqib (AZN)": round(competitor, 2), "Təklif (AZN)": suggestion})
        st.success("Məhsul əlavə olundu.")

st.header("Məhsullar")
if st.session_state.products:
    df = pd.DataFrame(st.session_state.products)
    st.dataframe(df, use_container_width=True)
    st.download_button("Məhsul siyahısını CSV yüklə", df.to_csv(index=False).encode("utf-8-sig"), "seven_products.csv", "text/csv")
    if st.button("Siyahını təmizlə"):
        st.session_state.products = []
        st.rerun()
else:
    st.info("Siyahı hələ boşdur.")
st.caption("Qiymət təklifləri avtomatik tətbiq edilmir; son qərarı əl ilə ver.")
