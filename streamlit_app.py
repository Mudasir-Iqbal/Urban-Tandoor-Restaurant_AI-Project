"""Urban Tandoor admin dashboard. Run with: streamlit run streamlit_app.py"""
from __future__ import annotations

import io
import json
import os
from datetime import datetime

import pandas as pd
import plotly.express as px
import streamlit as st

from app.ui.api_client import APIError, RestaurantAPI
from app.ui.sample_data import BRANCHES, fresh_inventory, fresh_menu, fresh_orders

st.set_page_config(page_title="Urban Tandoor | Operations", page_icon="🍽️", layout="wide")

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Playfair+Display:wght@600;700&display=swap');
:root { --ut-ink:#20251f; --ut-muted:#72796f; --ut-cream:#f7f5ef; --ut-green:#244b38; --ut-gold:#c99b4b; }
.stApp { background:var(--ut-cream); color:var(--ut-ink); font-family:'DM Sans',sans-serif; }
[data-testid="stSidebar"] { background:#1f382c; }
[data-testid="stSidebar"] * { color:#f7f5ef !important; }
.hero { padding:1.2rem 1.5rem; border-radius:18px; background:linear-gradient(115deg,#203e30,#42624a); color:#fff; margin-bottom:1rem; }
.hero h1 { font-family:'Playfair Display',serif; font-size:2.2rem; margin:0; color:#fff; }
.hero p { color:#e4e9df; margin:.35rem 0 0; }
.eyebrow { letter-spacing:.14em; text-transform:uppercase; font-size:.7rem; color:#d9bd86; font-weight:700; }
.kpi { background:#fff; border:1px solid #e9e5d9; border-radius:14px; padding:1rem 1.1rem; min-height:112px; }
.kpi-label { color:#72796f; font-size:.78rem; font-weight:600; }
.kpi-value { font-size:1.7rem; font-weight:700; color:#244b38; margin-top:.25rem; }
.kpi-note { color:#8a8f85; font-size:.72rem; margin-top:.1rem; }
.section-title { font-family:'Playfair Display',serif; font-size:1.35rem; color:#244b38; margin:.3rem 0 .8rem; }
div[data-testid="stMetric"] { background:#fff; border:1px solid #e9e5d9; border-radius:14px; padding:12px 15px; }
.stButton button[kind="primary"] { background:#244b38; border-color:#244b38; }
div[data-testid="stDataFrame"] { background:#fff; border-radius:12px; }
</style>
""", unsafe_allow_html=True)

def secret_value(key: str) -> str:
    try:
        return str(st.secrets.get(key, "")).strip()
    except Exception:
        return os.getenv(key, "").strip()

api_url = secret_value("API_BASE_URL")
gemini_key = secret_value("GOOGLE_API_KEY") or secret_value("GEMINI_API_KEY")
api = RestaurantAPI(api_url)

if "menu_demo" not in st.session_state:
    st.session_state.menu_demo = fresh_menu()
if "inventory_demo" not in st.session_state:
    st.session_state.inventory_demo = fresh_inventory()
if "orders_demo" not in st.session_state:
    st.session_state.orders_demo = fresh_orders()
if "cart" not in st.session_state:
    st.session_state.cart = []
if "chat_history" not in st.session_state:
    st.session_state.chat_history = []

def get_menu() -> tuple[list[dict], bool, str]:
    if api.configured:
        try:
            payload = api.list_menu(limit=100)
            return payload.get("items", []), True, ""
        except APIError as exc:
            return st.session_state.menu_demo, False, str(exc)
    return st.session_state.menu_demo, False, "API_BASE_URL is not configured."

def money(value: float) -> str:
    return f"PKR {value:,.0f}"

def hero(title: str, subtitle: str) -> None:
    st.markdown(f'<div class="hero"><div class="eyebrow">Urban Tandoor · Restaurant operations</div><h1>{title}</h1><p>{subtitle}</p></div>', unsafe_allow_html=True)

def kpi(label: str, value: str, note: str) -> None:
    st.markdown(f'<div class="kpi"><div class="kpi-label">{label}</div><div class="kpi-value">{value}</div><div class="kpi-note">{note}</div></div>', unsafe_allow_html=True)

def branch_name(branch_id: str) -> str:
    return next((b["name"] for b in BRANCHES if b["branch_id"] == branch_id), branch_id)

def save_demo_menu(items: list[dict]) -> None:
    st.session_state.menu_demo = items

with st.sidebar:
    st.markdown("## 🍽️ Urban Tandoor")
    st.caption("RESTAURANT MANAGEMENT")
    page = st.radio("WORKSPACE", ["Overview", "Menu management", "Branches", "Inventory", "Cart & orders", "Knowledge base", "AI assistant", "Sales analytics"], label_visibility="collapsed")
    st.divider()
    st.caption("SYSTEM STATUS")
    if api.configured:
        try:
            health = api.health()
            connected = health.get("database", {}).get("status") == "connected"
            st.success("API connected")
            st.caption("MongoDB: " + ("connected" if connected else "degraded"))
        except APIError as exc:
            st.error("API unavailable")
            st.caption(str(exc)[:160])
    else:
        st.warning("Demo mode")
        st.caption("Add API_BASE_URL in Streamlit secrets to connect the backend.")
    st.divider()
    st.caption("Prototype · Sample operational data is session-only")

menu, menu_live, menu_error = get_menu()
orders = st.session_state.orders_demo
inventory = st.session_state.inventory_demo

if page == "Overview":
    hero("Good food. Better operations.", "A clear view of your restaurant, branches and daily performance.")
    if not menu_live:
        st.info("You are viewing sample data. Menu changes are kept in this browser session until the FastAPI backend is connected.")
    completed = [o for o in orders if o["status"] == "Completed"]
    revenue = sum(o["total"] for o in completed)
    low_stock = sum(1 for i in inventory if i["on_hand"] <= i["reorder_level"])
    c1,c2,c3,c4 = st.columns(4)
    with c1: kpi("Today's sample revenue", money(revenue), "From demo completed orders")
    with c2: kpi("Orders", str(len(orders)), "Across sample branches")
    with c3: kpi("Menu items", str(len(menu)), "Live API" if menu_live else "Sample menu")
    with c4: kpi("Low-stock alerts", str(low_stock), "Ingredients at reorder level")
    st.markdown('<div class="section-title">Revenue snapshot</div>', unsafe_allow_html=True)
    chart_data = pd.DataFrame({"Day":["Mon","Tue","Wed","Thu","Fri","Sat","Sun"],"Revenue":[18200,21400,19800,25300,28900,34700,31200]})
    left,right = st.columns([1.65,1])
    with left:
        fig = px.area(chart_data, x="Day", y="Revenue", markers=True, title="Weekly revenue · sample figures")
        fig.update_traces(line_color="#315b43", fillcolor="rgba(49,91,67,.12)")
        fig.update_layout(paper_bgcolor="rgba(0,0,0,0)",plot_bgcolor="rgba(0,0,0,0)",margin=dict(l=10,r=10,t=50,b=10),yaxis_title="PKR")
        st.plotly_chart(fig,use_container_width=True)
    with right:
        st.markdown("**Branch pulse**")
        for branch in BRANCHES:
            count = sum(1 for o in orders if o["branch_id"] == branch["branch_id"])
            st.write(f"**{branch['name']}**")
            st.progress(min(count/6,1.0), text=f"{count} sample orders · {branch['status']}")
    st.markdown("**Recent orders**")
    st.dataframe(pd.DataFrame(orders).rename(columns={"order_id":"Order","branch_id":"Branch","customer":"Customer","total":"Total (PKR)","status":"Status","channel":"Channel"}), use_container_width=True, hide_index=True)

elif page == "Menu management":
    hero("Menu management", "Manage dishes, pricing and availability through the FastAPI service.")
    if not menu_live:
        st.warning(f"Backend is not connected: {menu_error} Showing editable sample data only; these changes are not saved to MongoDB.")
    search_col, cat_col, avail_col = st.columns([2,1,1])
    with search_col: query = st.text_input("Search dishes", placeholder="Search by name...")
    with cat_col: category = st.selectbox("Category", ["All"] + sorted({m.get("category","") for m in menu}))
    with avail_col: available_only = st.selectbox("Availability", ["All","Available","Unavailable"])
    shown = [m for m in menu if query.lower() in m.get("name","").lower() and (category=="All" or m.get("category")==category) and (available_only=="All" or m.get("is_available",False)==(available_only=="Available"))]
    st.caption(f"{len(shown)} menu items")
    if shown:
        table = [{ "ID":m.get("item_id"),"Dish":m.get("name"),"Category":m.get("category"),"Price (PKR)":m.get("price_pkr"),"Available":"Yes" if m.get("is_available") else "No","Branches":", ".join(m.get("branch_ids",[]))} for m in shown]
        st.dataframe(pd.DataFrame(table), use_container_width=True, hide_index=True)
    with st.expander("＋ Add a menu item", expanded=False):
        with st.form("add_menu_item", clear_on_submit=True):
            a,b = st.columns(2)
            item_id = a.text_input("Item ID", placeholder="DISH-007")
            name = b.text_input("Dish name")
            desc = st.text_area("Description")
            c,d = st.columns(2)
            new_cat = c.selectbox("Category", ["Rice","BBQ","Karahi","Bread","Drinks","Vegetarian","Dessert","Other"])
            price = d.number_input("Price (PKR)", min_value=1.0, value=500.0, step=10.0)
            branch_ids = st.multiselect("Available at branches", [b["branch_id"] for b in BRANCHES], default=["KHI-01"])
            available = st.checkbox("Available", value=True)
            submitted = st.form_submit_button("Add dish", type="primary")
        if submitted:
            payload = {"item_id":item_id.strip(),"name":name.strip(),"description":desc,"category":new_cat,"price_pkr":price,"is_available":available,"tags":[],"allergens":[],"branch_ids":branch_ids}
            try:
                if menu_live:
                    api.create_menu_item(payload)
                    st.success("Menu item saved to FastAPI / MongoDB.")
                else:
                    if not item_id.strip() or not name.strip() or any(m["item_id"]==item_id.strip() for m in st.session_state.menu_demo):
                        raise ValueError("Enter a unique item ID and a dish name.")
                    st.session_state.menu_demo.append(payload)
                    st.success("Added to session-only sample menu.")
                st.rerun()
            except (APIError, ValueError) as exc:
                st.error(str(exc))
    with st.expander("Edit or remove a menu item"):
        if menu:
            selected = st.selectbox("Choose item", [m["item_id"] for m in menu], format_func=lambda x: next((m["name"] for m in menu if m["item_id"]==x),x))
            item = next(m for m in menu if m["item_id"]==selected)
            with st.form("edit_menu_item"):
                ename = st.text_input("Name", value=item["name"])
                eprice = st.number_input("Price (PKR)", min_value=1.0, value=float(item["price_pkr"]))
                eavailable = st.checkbox("Available", value=item["is_available"])
                esave = st.form_submit_button("Save changes", type="primary")
            if esave:
                try:
                    if menu_live:
                        api.update_menu_item(selected, {"name":ename,"price_pkr":eprice,"is_available":eavailable})
                    else:
                        item.update({"name":ename,"price_pkr":eprice,"is_available":eavailable})
                    st.success("Changes saved." if menu_live else "Updated in session-only demo data.")
                    st.rerun()
                except APIError as exc: st.error(str(exc))
            if st.button("Delete selected item", type="secondary"):
                try:
                    if menu_live: api.delete_menu_item(selected)
                    else: st.session_state.menu_demo = [m for m in st.session_state.menu_demo if m["item_id"] != selected]
                    st.success("Item deleted.")
                    st.rerun()
                except APIError as exc: st.error(str(exc))
        else:
            st.info("No menu items to edit.")

elif page == "Branches":
    hero("Branch network", "A multi-location view of your restaurant operations.")
    st.info("Branch records below are sample data. Persistent branch CRUD is part of the next backend milestone.")
    cols = st.columns(3)
    for idx, branch in enumerate(BRANCHES):
        with cols[idx]:
            st.markdown(f"### {branch['name']}")
            st.caption(f"{branch['branch_id']} · {branch['city']}")
            st.success(branch["status"]) if branch["status"]=="Open" else st.warning(branch["status"])
            branch_orders = [o for o in orders if o["branch_id"]==branch["branch_id"]]
            st.metric("Sample orders",len(branch_orders))
            st.metric("Sample sales",money(sum(o["total"] for o in branch_orders)))
    st.markdown("**Branch directory**")
    st.dataframe(pd.DataFrame(BRANCHES),use_container_width=True,hide_index=True)

elif page == "Inventory":
    hero("Inventory control", "Track ingredients and spot low-stock items before service is affected.")
    branch_filter = st.selectbox("Branch",["All"]+[b["branch_id"] for b in BRANCHES])
    rows = [i for i in st.session_state.inventory_demo if branch_filter=="All" or i["branch_id"]==branch_filter]
    low = [i for i in rows if i["on_hand"]<=i["reorder_level"]]
    a,b,c = st.columns(3)
    with a: st.metric("Tracked ingredients",len(rows))
    with b: st.metric("Low stock",len(low),delta="Reorder required" if low else "Healthy")
    with c: st.metric("Estimated stock value",money(sum(i["on_hand"]*i["cost"] for i in rows)))
    st.dataframe(pd.DataFrame([{**i,"Branch":branch_name(i["branch_id"]),"Stock status":"LOW" if i["on_hand"]<=i["reorder_level"] else "Healthy"} for i in rows]),use_container_width=True,hide_index=True)
    if low:
        st.warning("Reorder attention: " + ", ".join(i["ingredient"] for i in low))
    st.markdown("**Adjust stock (session-only demo)**")
    with st.form("stock_adjust"):
        names = [i["ingredient"] for i in rows]
        ingredient = st.selectbox("Ingredient",names)
        adjustment = st.number_input("Quantity adjustment (+ receive / - use)",value=0.0,step=1.0)
        adjust = st.form_submit_button("Apply adjustment")
    if adjust:
        target = next(i for i in st.session_state.inventory_demo if i["ingredient"]==ingredient and (branch_filter=="All" or i["branch_id"]==branch_filter))
        if target["on_hand"]+adjustment < 0: st.error("Stock cannot become negative.")
        else:
            target["on_hand"] += adjustment
            st.success(f"Updated {ingredient}: {target['on_hand']} {target['unit']} on hand.")
            st.rerun()

elif page == "Cart & orders":
    hero("Cart & order desk", "Build a sample order and follow its service status.")
    st.caption("Orders and cart are currently session-only demo records. The current FastAPI backend does not yet expose order endpoints.")
    left,right = st.columns([1,1.2])
    with left:
        st.markdown("**Create an order**")
        if menu:
            selected_dish = st.selectbox("Menu item", [m["item_id"] for m in menu], format_func=lambda x: next((f"{m['name']} · {money(m['price_pkr'])}" for m in menu if m["item_id"]==x),x))
            qty = st.number_input("Quantity",min_value=1,max_value=30,value=1)
            if st.button("Add to cart",type="primary"):
                dish = next(m for m in menu if m["item_id"]==selected_dish)
                existing = next((x for x in st.session_state.cart if x["item_id"]==selected_dish),None)
                if existing: existing["quantity"] += qty
                else: st.session_state.cart.append({"item_id":selected_dish,"name":dish["name"],"price":dish["price_pkr"],"quantity":qty})
                st.rerun()
        if st.session_state.cart:
            st.dataframe(pd.DataFrame(st.session_state.cart),use_container_width=True,hide_index=True)
            total = sum(x["price"]*x["quantity"] for x in st.session_state.cart)
            st.metric("Cart total",money(total))
            customer = st.text_input("Customer name",value="Walk-in")
            branch = st.selectbox("Order branch",[b["branch_id"] for b in BRANCHES if b["status"]=="Open"])
            channel = st.selectbox("Order channel",["Dine-in","Pickup","Delivery"])
            if st.button("Place demo order"):
                st.session_state.orders_demo.insert(0,{"order_id":f"UT-{datetime.now():%H%M%S}","branch_id":branch,"customer":customer,"items":sum(x["quantity"] for x in st.session_state.cart),"total":total,"status":"New","channel":channel})
                st.session_state.cart=[]
                st.success("Demo order created in this session.")
                st.rerun()
        else: st.caption("Your cart is empty.")
    with right:
        st.markdown("**Order queue**")
        for order in st.session_state.orders_demo:
            with st.container(border=True):
                c1,c2 = st.columns([2,1])
                c1.markdown(f"**{order['order_id']}** · {order['customer']}")
                c1.caption(f"{branch_name(order['branch_id'])} · {order['channel']} · {order['items']} items")
                c2.markdown(f"**{money(order['total'])}**")
                status_options = ["New","Preparing","Ready","Completed","Cancelled"]
                current = order["status"] if order["status"] in status_options else "New"
                new_status = st.selectbox("Status",status_options,index=status_options.index(current),key=f"status_{order['order_id']}",label_visibility="collapsed")
                if new_status != order["status"]:
                    order["status"]=new_status
                    st.rerun()

elif page == "Knowledge base":
    hero("Knowledge base", "Upload restaurant Excel workbooks and turn each non-empty row into searchable Gemini embeddings.")
    st.markdown("""
    Upload an **.xlsx** workbook containing menu, branches, ingredients, policies or other restaurant information.
    Every sheet is processed. Empty rows are skipped. Original row fields and their embedding vectors are stored in MongoDB's
    `knowledge_chunks` collection. Re-uploading the same workbook updates matching rows instead of duplicating them.
    """)
    st.info("Limits: .xlsx only, maximum 10 MB and 5,000 non-empty rows per workbook. The backend needs a Gemini API key.")
    workbook = st.file_uploader("Choose restaurant Excel workbook", type=["xlsx"], key="knowledge_excel")
    if workbook is not None:
        file_bytes = workbook.getvalue()
        st.caption(f"Selected: {workbook.name} · {len(file_bytes) / 1024:.1f} KB")
        if len(file_bytes) > 10 * 1024 * 1024:
            st.error("This workbook exceeds the 10 MB limit.")
        else:
            try:
                excel = pd.ExcelFile(io.BytesIO(file_bytes), engine="openpyxl")
                preview_tabs = st.tabs(excel.sheet_names)
                total_rows = 0
                for tab, sheet_name in zip(preview_tabs, excel.sheet_names):
                    frame = pd.read_excel(excel, sheet_name=sheet_name)
                    frame = frame.dropna(how="all")
                    total_rows += len(frame)
                    with tab:
                        st.caption(f"{len(frame):,} non-empty rows · {len(frame.columns)} columns")
                        st.dataframe(frame.head(20), use_container_width=True, hide_index=True)
                st.metric("Rows ready for embedding", f"{total_rows:,}")
                admin_token = secret_value("KNOWLEDGE_UPLOAD_TOKEN")
                if not api.configured:
                    st.warning("Backend is not connected. Configure API_BASE_URL in Streamlit secrets.")
                elif not admin_token:
                    st.warning("Configure KNOWLEDGE_UPLOAD_TOKEN in Streamlit secrets. It must match the backend token.")
                elif st.button("Upload workbook & generate embeddings", type="primary", disabled=total_rows == 0):
                    with st.spinner("Reading workbook, generating Gemini embeddings and saving rows to MongoDB..."):
                        result = api.upload_excel_knowledge(workbook.name, file_bytes, admin_token)
                    st.success("Workbook successfully embedded and saved to MongoDB.")
                    a, b, d = st.columns(3)
                    a.metric("Rows processed", result.get("rows_processed", 0))
                    b.metric("New rows", result.get("inserted", 0))
                    d.metric("Updated rows", result.get("updated", 0))
                    st.caption(f"Collection: {result.get('collection')} · Model: {result.get('embedding_model')} · Dimensions: {result.get('embedding_dimensions')}")
                    st.code(result.get("source_id", ""), language="text")
            except Exception as exc:
                st.error(f"Could not preview or upload this workbook: {exc}")

elif page == "AI assistant":
    hero("Your Urban Tandoor waiter", "Tell me what you feel like eating. I'll guide you through the menu, suggest pairings and prepare your order.")
    st.caption("Live menu and prices are read from MongoDB through FastAPI. Recommendations are never added without your approval.")
    if not api.configured or not menu_live:
        st.error("The live restaurant database is not available. Connect the backend and load the MongoDB menu before taking customer orders.")
    else:
        if "chat_cart" not in st.session_state:
            st.session_state.chat_cart = []
        if "chat_cart_lines" not in st.session_state:
            st.session_state.chat_cart_lines = []
        if "chat_total" not in st.session_state:
            st.session_state.chat_total = 0.0

        customer_col, branch_col, channel_col = st.columns([1.2, 1, 1])
        with customer_col:
            waiter_customer = st.text_input("Customer name", key="waiter_customer", placeholder="Name (optional)")
        with branch_col:
            branch_options = [b["branch_id"] for b in BRANCHES]
            waiter_branch = st.selectbox("Branch", branch_options, format_func=lambda x: branch_name(x), key="waiter_branch")
        with channel_col:
            waiter_channel = st.selectbox("Service", ["Dine-in", "Pickup", "Delivery"], key="waiter_channel")

        control_col, _ = st.columns([1, 4])
        with control_col:
            if st.button("Start new conversation", use_container_width=True):
                st.session_state.chat_history = []
                st.session_state.chat_cart = []
                st.session_state.chat_cart_lines = []
                st.session_state.chat_total = 0.0
                st.rerun()

        for message in st.session_state.chat_history:
            with st.chat_message(message["role"]):
                st.markdown(message["content"])

        if st.session_state.chat_cart:
            with st.container(border=True):
                st.markdown("**Current order**")
                menu_lookup = {item["item_id"]: item for item in menu}
                running_total = 0.0
                for row in st.session_state.chat_cart:
                    item = menu_lookup.get(row["item_id"])
                    if item:
                        line_total = float(item["price_pkr"]) * int(row["quantity"])
                        running_total += line_total
                        st.write(f'{row["quantity"]} × {item["name"]} · {money(line_total)}')
                st.metric("Current total", money(running_total))

        prompt = st.chat_input("e.g. Chicken biryani order karni hai...")
        if prompt:
            try:
                result = api.chat_turn({
                    "message": prompt,
                    "history": st.session_state.chat_history[-12:],
                    "cart": st.session_state.chat_cart,
                    "customer_name": waiter_customer,
                    "branch_id": waiter_branch,
                    "channel": waiter_channel,
                })
                st.session_state.chat_history.append({"role": "user", "content": prompt})
                st.session_state.chat_history.append({"role": "assistant", "content": result.get("reply", "I couldn't complete that request.")})
                st.session_state.chat_cart = result.get("cart", [])
                st.session_state.chat_cart_lines = result.get("cart_lines", [])
                st.session_state.chat_total = result.get("total_pkr", 0.0)
                if result.get("order"):
                    st.session_state.chat_last_order = result["order"]
                st.rerun()
            except APIError as exc:
                st.error(str(exc))

        if st.session_state.get("chat_last_order"):
            order = st.session_state.chat_last_order
            st.success(f'Last confirmed order: {order.get("order_id")} · {money(order.get("total_pkr", 0))}')
            st.caption("Order saved in MongoDB collection: orders")

elif page == "Sales analytics":
    hero("Sales & analytics", "Understand revenue patterns, order channels and branch performance.")
    st.info("All figures on this page are illustrative sample analytics, not actual restaurant transactions.")
    daily = pd.DataFrame({"Date":pd.date_range(end=pd.Timestamp.today().normalize(),periods=14),"Revenue":[18200,21400,19800,25300,28900,34700,31200,22500,24100,27800,26400,33100,35900,38200]})
    total = int(daily["Revenue"].sum())
    a,b,c = st.columns(3)
    with a: st.metric("14-day sample revenue",money(total))
    with b: st.metric("Average daily revenue",money(daily["Revenue"].mean()))
    with c: st.metric("Peak sample day",money(daily["Revenue"].max()))
    fig = px.line(daily,x="Date",y="Revenue",markers=True,title="Daily revenue trend")
    fig.update_traces(line_color="#315b43")
    fig.update_layout(paper_bgcolor="rgba(0,0,0,0)",plot_bgcolor="rgba(0,0,0,0)",yaxis_title="PKR")
    st.plotly_chart(fig,use_container_width=True)
    x,y = st.columns(2)
    with x:
        channels = pd.DataFrame({"Channel":["Dine-in","Pickup","Delivery"],"Orders":[42,25,33]})
        st.plotly_chart(px.pie(channels,names="Channel",values="Orders",hole=.55,title="Sample order mix"),use_container_width=True)
    with y:
        branch_sales = pd.DataFrame({"Branch":["DHA Phase 6","Gulshan-e-Iqbal"],"Sales":[185000,142000]})
        st.plotly_chart(px.bar(branch_sales,x="Branch",y="Sales",title="Sample sales by branch"),use_container_width=True)

st.markdown("---")
st.caption("Urban Tandoor · Internal operations workspace · Do not use demo figures for accounting or purchasing decisions.")
