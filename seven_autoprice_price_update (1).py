import streamlit as st
import pandas as pd
import re
import json
from pathlib import Path
from io import BytesIO

st.set_page_config(page_title="Seven AutoPrice", page_icon="💰")
st.title("Seven AutoPrice")

DATA_FILE = Path("seven_products_data.json")

def load_products():
    try:
        if DATA_FILE.exists():
            return json.loads(DATA_FILE.read_text(encoding="utf-8"))
    except Exception:
        pass
    return []

def save_products(products):
    try:
        DATA_FILE.write_text(json.dumps(products, ensure_ascii=False, indent=2), encoding="utf-8")
    except Exception as e:
        st.warning(f"Yaddaş faylına yazmaq mümkün olmadı: {e}")

if "products" not in st.session_state:
    st.session_state.products = load_products()

st.header("Məhsulları fayldan toplu yüklə")
st.write("CSV və Excel (.xlsx) faylları qəbul olunur. Sütunlar: Məhsul, Hazırkı qiymət, Minimum, Rəqib.")
template = pd.DataFrame([
    {"Məhsul": "Nümunə 1", "Hazırkı qiymət (AZN)": 10.00, "Minimum (AZN)": 5.00, "Rəqib (AZN)": 9.50},
    {"Məhsul": "Nümunə 2", "Hazırkı qiymət (AZN)": 48.00, "Minimum (AZN)": 39.00, "Rəqib (AZN)": 47.00},
])
st.download_button("CSV nümunəsini yüklə", template.to_csv(index=False).encode("utf-8-sig"), "seven_template.csv", "text/csv")
uploaded = st.file_uploader("CSV və ya Excel faylını seç", type=["csv", "xlsx"])

def norm(s):
    s = str(s).strip().lower()
    for a,b in [("ə","e"),("ı","i"),("ö","o"),("ü","u"),("ş","s"),("ç","c"),("ğ","g")]:
        s=s.replace(a,b)
    return re.sub(r"[^a-z0-9]+","",s)

if uploaded:
    try:
        raw=uploaded.getvalue()
        if uploaded.name.lower().endswith(".xlsx"):
            incoming=pd.read_excel(BytesIO(raw))
        else:
            incoming=None
            for enc in ["utf-8-sig","utf-8","cp1254","latin1"]:
                for sep in [None, ";", ",", "\t"]:
                    try:
                        df=pd.read_csv(BytesIO(raw),encoding=enc,sep=sep,engine="python" if sep is None else "c")
                        if len(df.columns)>1:
                            incoming=df
                            break
                    except Exception:
                        pass
                if incoming is not None:
                    break
            if incoming is None:
                raise ValueError("CSV faylı oxunmadı. Faylı yenidən saxla.")
        normalized={norm(c):c for c in incoming.columns}
        aliases={
            "Məhsul":["mehsul","product","productname","ad","mal"],
            "Hazırkı qiymət (AZN)": ["hazirkqiymetazn","hazirkqiymet","hazirkiqiymetazn","hazirkiqiymet","currentpriceazn","currentprice","price","satisqiymeti","qiymet"],
            "Minimum (AZN)": ["minimumazn","minimum","minpriceazn","minprice","minimumicaze","minqiymet"],
            "Rəqib (AZN)": ["reqibazn","reqib","competitorazn","competitorprice","competitor","enasa reqib","enasa reqib qiymeti","reqibqiymeti"],
        }
        chosen={}
        for target,keys in aliases.items():
            found=next((normalized[k] for k in keys if k in normalized),None)
            if found is None:
                candidates=list(normalized.keys())
                if target=="Məhsul":
                    found=next((normalized[c] for c in candidates if any(x in c for x in ["mehsul","product","maladi"])),None)
                elif target=="Hazırkı qiymət (AZN)":
                    found=next((normalized[c] for c in candidates if ("qiym" in c or "price" in c) and any(x in c for x in ["hazir","current","satis","price"])),None)
                elif target=="Minimum (AZN)":
                    found=next((normalized[c] for c in candidates if "min" in c),None)
                elif target=="Rəqib (AZN)":
                    found=next((normalized[c] for c in candidates if any(x in c for x in ["reqib","competitor","lowest"])),None)
            chosen[target]=found
        if any(v is None for v in chosen.values()) and len(incoming.columns)>=4:
            chosen=dict(zip(list(aliases.keys()),list(incoming.columns[:4])))
        incoming=incoming[[chosen[k] for k in aliases]].copy()
        incoming.columns=list(aliases.keys())
        for c in ["Hazırkı qiymət (AZN)","Minimum (AZN)","Rəqib (AZN)"]:
            incoming[c]=incoming[c].astype(str).str.replace(",",".",regex=False)
            incoming[c]=pd.to_numeric(incoming[c],errors="coerce")
        incoming=incoming.dropna(subset=["Məhsul","Hazırkı qiymət (AZN)","Minimum (AZN)","Rəqib (AZN)"])
        incoming["Təklif (AZN)"]=incoming.apply(lambda r:max(round(r["Rəqib (AZN)"]-0.01,2),r["Minimum (AZN)"]),axis=1)
        st.subheader("Ön baxış")
        st.dataframe(incoming,use_container_width=True)
        if st.button("Fayldakı məhsulları siyahıya əlavə et"):
            st.session_state.products.extend(incoming.to_dict(orient="records"))
            save_products(st.session_state.products)
            st.success(f"{len(incoming)} məhsul əlavə edildi.")
    except Exception as e:
        st.error(f"Fayl oxunmadı: {e}")

st.divider()
st.header("Əl ilə məhsul əlavə et")
with st.form("manual"):
    name=st.text_input("Məhsulun adı")
    current=st.number_input("Hazırkı satış qiyməti (AZN)",min_value=0.0,value=10.0,step=0.01)
    minimum=st.number_input("Minimum icazə verilən qiymət (AZN)",min_value=0.0,value=5.0,step=0.01)
    competitor=st.number_input("Ən aşağı rəqib qiyməti (AZN)",min_value=0.0,value=10.0,step=0.01)
    submitted=st.form_submit_button("Məhsulu əlavə et")
if submitted:
    if not name.strip():
        st.warning("Məhsulun adını daxil et.")
    elif minimum>current:
        st.warning("Minimum qiymət hazırkı qiymətdən yüksəkdir.")
    else:
        st.session_state.products.append({"Məhsul":name.strip(),"Hazırkı qiymət (AZN)":round(current,2),"Minimum (AZN)":round(minimum,2),"Rəqib (AZN)":round(competitor,2),"Təklif (AZN)":max(round(competitor-0.01,2),minimum)})
        save_products(st.session_state.products)
        st.success("Məhsul əlavə olundu.")


st.divider()
st.header("Rəqib qiymətlərini fayldan yenilə")
st.write("Bu faylda yalnız Məhsul və yeni Rəqib (AZN) sütunları olmalıdır. Mövcud məhsulların minimum və satış qiymətləri qorunur.")
update_template = pd.DataFrame([
    {"Məhsul": "Kabel", "Rəqib (AZN)": 8.00},
    {"Məhsul": "Powered k", "Rəqib (AZN)": 47.00},
])
st.download_button("Qiymət yeniləmə nümunəsini yüklə", update_template.to_csv(index=False).encode("utf-8-sig"), "seven_price_update_template.csv", "text/csv")
price_file = st.file_uploader("Yeni rəqib qiymətləri faylını seç", type=["csv", "xlsx"], key="price_update_upload")

def read_price_update(file):
    raw=file.getvalue()
    if file.name.lower().endswith(".xlsx"):
        df=pd.read_excel(BytesIO(raw))
    else:
        df=None
        for enc in ["utf-8-sig", "utf-8", "cp1254", "latin1"]:
            for sep in [None, ";", ",", "\t"]:
                try:
                    candidate=pd.read_csv(BytesIO(raw), encoding=enc, sep=sep, engine="python" if sep is None else "c")
                    if len(candidate.columns)>=2:
                        df=candidate; break
                except Exception:
                    pass
            if df is not None: break
        if df is None: raise ValueError("CSV faylı oxunmadı")
    cols={norm(c):c for c in df.columns}
    product_col=next((cols[k] for k in ["mehsul","product","productname","ad","mal"] if k in cols),None)
    competitor_col=next((cols[k] for k in ["reqibazn","reqib","competitorazn","competitorprice","competitor","reqibqiymeti","yenireqibqiymeti"] if k in cols),None)
    if product_col is None or competitor_col is None:
        if len(df.columns)>=2: product_col,competitor_col=df.columns[:2]
        else: raise ValueError("Məhsul və Rəqib qiyməti sütunları tapılmadı")
    result=df[[product_col,competitor_col]].copy()
    result.columns=["Məhsul","Rəqib (AZN)"]
    result["Məhsul"]=result["Məhsul"].astype(str).str.strip()
    result["Rəqib (AZN)"]=result["Rəqib (AZN)"].astype(str).str.replace(",", ".", regex=False)
    result["Rəqib (AZN)"]=pd.to_numeric(result["Rəqib (AZN)"], errors="coerce")
    result=result.dropna(subset=["Məhsul","Rəqib (AZN)"])
    return result

if price_file:
    try:
        price_updates=read_price_update(price_file)
        st.subheader("Yeniləmə ön baxışı")
        st.dataframe(price_updates, use_container_width=True)
        if st.session_state.products:
            existing_names=[norm(p.get("Məhsul", "")) for p in st.session_state.products]
            matched=sum(1 for n in price_updates["Məhsul"] if norm(n) in existing_names)
            st.caption(f"Fayldakı sətirlər: {len(price_updates)} | Uyğunlaşan sətirlər: {matched}")
        else:
            st.info("Əvvəlcə məhsul siyahısı yaradılmalıdır.")
        if st.button("Rəqib qiymətlərini yenilə", key="apply_price_updates"):
            if not st.session_state.products:
                st.warning("Məhsul siyahısı boşdur.")
            else:
                lookup={norm(row["Məhsul"]):float(row["Rəqib (AZN)"]) for _,row in price_updates.iterrows()}
                changed=0
                for product in st.session_state.products:
                    key=norm(product.get("Məhsul", ""))
                    if key in lookup:
                        product["Rəqib (AZN)"]=round(lookup[key],2)
                        product["Təklif (AZN)"]=max(round(lookup[key]-0.01,2),float(product.get("Minimum (AZN)",0)))
                        changed+=1
                save_products(st.session_state.products)
                st.success(f"{changed} məhsul yeniləndi. Minimum qiymətlər qorundu.")
                st.rerun()
    except Exception as e:
        st.error(f"Yeniləmə faylı oxunmadı: {e}")

st.header("Məhsul axtarışı")
search_term = st.text_input("Məhsul adını yaz", placeholder="Məsələn: Kabel, adapter...")
if st.session_state.products:
    search_df = pd.DataFrame(st.session_state.products)
    if search_term.strip():
        search_df = search_df[search_df["Məhsul"].astype(str).str.contains(search_term.strip(), case=False, na=False)]
    st.caption(f"Tapılan məhsul: {len(search_df)}")
    if len(search_df):
        st.dataframe(search_df, use_container_width=True, hide_index=True)
    elif search_term.strip():
        st.info("Bu adda məhsul tapılmadı.")

st.header("Məhsullar — redaktə")
if st.session_state.products:
    df=pd.DataFrame(st.session_state.products)
    base_cols=["Məhsul","Hazırkı qiymət (AZN)","Minimum (AZN)","Rəqib (AZN)"]
    for col in base_cols:
        if col not in df.columns:
            df[col]=0 if col!="Məhsul" else ""
    editable=df[base_cols].copy()
    editable["Sil"] = False
    edited=st.data_editor(editable, use_container_width=True, num_rows="dynamic", column_config={
        "Məhsul":st.column_config.TextColumn("Məhsul"),
        "Hazırkı qiymət (AZN)":st.column_config.NumberColumn(format="%.2f"),
        "Minimum (AZN)":st.column_config.NumberColumn(format="%.2f"),
        "Rəqib (AZN)":st.column_config.NumberColumn(format="%.2f"),
        "Sil":st.column_config.CheckboxColumn("Sil",help="Bu sətri silmək üçün işarələ"),
    }, key="product_editor")
    edited=edited.dropna(subset=["Məhsul"])
    edited["Təklif (AZN)"]=edited.apply(lambda r:max(round(float(r["Rəqib (AZN)"])-0.01,2),float(r["Minimum (AZN)"])),axis=1)
    if st.button("Dəyişiklikləri yadda saxla"):
        edited=edited[~edited["Sil"]].drop(columns=["Sil"])
        st.session_state.products=edited.to_dict(orient="records")
        save_products(st.session_state.products)
        st.success("Dəyişikliklər yadda saxlanıldı və təkliflər yenidən hesablandı.")
        st.rerun()
    preview=edited.drop(columns=["Sil"])
    st.subheader("Cari təkliflər")
    st.dataframe(preview,use_container_width=True)
    st.download_button("Siyahını CSV yüklə",preview.to_csv(index=False).encode("utf-8-sig"),"seven_products.csv","text/csv")
    if st.button("Siyahını təmizlə"):
        st.session_state.products=[]
        save_products(st.session_state.products)
        st.rerun()
else:
    st.info("Siyahı hələ boşdur.")
st.caption("Təklif qiyməti hesablanır, lakin Birmarketdə avtomatik tətbiq edilmir.")
