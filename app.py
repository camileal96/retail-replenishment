import math
from pathlib import Path
import pandas as pd
import streamlit as st

st.set_page_config(page_title='Retail Replenishment', layout='wide')
@st.cache_data
def load_data():
    return pd.read_csv(Path(__file__).with_name('product_monthly.csv'), dtype={'StockCode':str})

def recommend(daily, stock, lead, coverage):
    return max(0, math.ceil(daily * (lead + coverage) - stock))

df = load_data()
products = df.groupby('StockCode').agg(Description=('Description','first'), Units=('Quantity','sum'), Revenue=('Revenue','sum')).sort_values('Units',ascending=False)
monthly = df.groupby('Month')[['Quantity','Revenue']].sum()
st.title('Retail Inventory Replenishment')
st.caption('UCI Online Retail | December 2010 – November 2011 | Gross positive sales')
a,b = st.tabs(['Analytical dashboard','Replenishment calculator'])
with a:
    c1,c2,c3 = st.columns(3)
    c1.metric('Gross sales revenue',f"£{df.Revenue.sum():,.0f}")
    c2.metric('Units sold',f"{df.Quantity.sum():,}")
    c3.metric('Active SKUs',f"{len(products):,}")
    st.subheader('Monthly demand and revenue')
    c1,c2=st.columns(2)
    with c1: st.bar_chart(monthly.Quantity, x_label='Month', y_label='Units sold')
    with c2: st.line_chart(monthly.Revenue, x_label='Month', y_label='Revenue (£)')
    st.subheader('Top 10 products by units sold')
    top=products.head(10).copy()
    top['Product']=top.index+' | '+top.Description
    st.bar_chart(top.set_index('Product').Units, horizontal=True, sort='-y')
    share=top.Units.sum()/products.Units.sum()*100
    st.metric('Top 10 share of total units',f'{share:.2f}%')
    st.progress(share/100)
    st.caption('The remaining share is spread across other SKUs. Historical sales are a proxy for demand, not proof of stockouts.')
    st.subheader('Product performance')
    st.dataframe(products.assign(Daily_Demand=products.Units/365),use_container_width=True)
with b:
    st.subheader('Calculate a suggested purchase order')
    sku=st.selectbox('Product',products.index,format_func=lambda x:f'{x} | {products.loc[x,"Description"]}')
    period=st.radio('Historical demand basis',['Full year (365 days)','Most recent 3 months (91 days)'],horizontal=True)
    selected=df[df.StockCode==sku]
    daily=selected.Quantity.sum()/365 if period.startswith('Full') else selected.loc[selected.Month>='2011-09','Quantity'].sum()/91
    st.metric('Estimated daily demand',f'{daily:,.2f} units')
    trend=selected.set_index('Month').Quantity.reindex(monthly.index,fill_value=0)
    st.bar_chart(trend,x_label='Month',y_label='Units sold')
    stock=st.number_input('Current inventory (units)',min_value=0,value=100,step=1)
    lead=st.number_input('Supplier lead time (days)',min_value=0,value=30,step=1)
    coverage=st.number_input('Desired coverage after delivery (days)',min_value=1,value=30,step=1)
    if st.button('Calculate recommendation',type='primary'):
        qty=recommend(daily,stock,lead,coverage)
        st.metric('Suggested purchase quantity',f'{qty:,} units')
        st.write(f'Expected demand during lead time: {daily*lead:,.1f} units')
        st.write(f'Target coverage after delivery: {daily*coverage:,.1f} units')
        if daily*lead>stock: st.warning('Potential stockout before delivery under the selected demand assumption. Consider expediting or alternative supply.')
        else: st.info('Current stock covers estimated lead-time demand under this assumption.')
        if daily==0: st.warning('No recorded sales in the selected period; review the product before relying on this estimate.')
    st.caption('Formula: max(0, ceiling(daily demand × (lead time + coverage) − current stock)). Assumes no outstanding orders, constant demand and no safety stock. Inputs are user scenarios, not observed inventory records.')
st.caption('Source: Chen, D. (2015). Online Retail [Data set]. UCI Machine Learning Repository. https://doi.org/10.24432/C5BW33')
