import streamlit as st
import pandas as pd
from pymongo import MongoClient
import redis

# ----------- CONNECTIONS ---------------
client = MongoClient("mongodb://localhost:27017")
db = client["ecommerce"]
products_collection = db["products"]

r = redis.Redis(host='localhost', port=6379, decode_responses=True)

USER_ID = "user1"  # Simulated user

# --- Helper Functions ---
def get_cart():
    cart = r.hgetall(f"cart:{USER_ID}")
    items = []
    for product_id, quantity in cart.items():
        product = products_collection.find_one({"ID": int(product_id)})
        if product:
            items.append({
                "ID": int(product_id),
                "Product": product["Product Name"],
                "Price": product["Price"],
                "Quantity": int(quantity),
                "Subtotal": product["Price"] * int(quantity)
            })
    return items

# --- Sidebar: Shopping Cart ---
st.sidebar.title("Shopping Cart")

cart_items = get_cart()
if cart_items:
    for item in cart_items:
        col1, col2 = st.sidebar.columns([3, 1])
        col1.write(f"**{item['Product']}** x{item['Quantity']}")
        col2.write(f"${item['Subtotal']:.2f}")
        if st.sidebar.button("Remove", key=f"remove_{item['ID']}"):
            r.hdel(f"cart:{USER_ID}", str(item["ID"]))
            st.rerun()

    total = sum(item["Subtotal"] for item in cart_items)
    st.sidebar.markdown(f"### Total: ${total:.2f}")

    if st.sidebar.button("Clear Cart"):
        r.delete(f"cart:{USER_ID}")
        st.rerun()
else:
    st.sidebar.write("Cart is empty.")

# --- Main: Product Catalog ---
st.title("E-Commerce Store")

products = list(products_collection.find())

# Filter by category
categories = ["All"] + sorted(set(p["Category"] for p in products))
selected = st.selectbox("Filter by Category", categories)

if selected != "All":
    products = [p for p in products if p["Category"] == selected]

# Display products in a grid
cols = st.columns(3)
for i, product in enumerate(products):
    with cols[i % 3]:
        st.subheader(product["Product Name"])
        st.write(f"**${product['Price']:.2f}**")
        st.write(f"Category: {product['Category']}")
        st.write(f"In stock: {product['Quantity Available']}")
        if st.button("Add to Cart", key=f"add_{product['ID']}"):
            r.hincrby(f"cart:{USER_ID}", str(product["ID"]), 1)
            st.rerun()

