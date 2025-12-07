import streamlit as st
import pandas as pd
import folium
from folium.plugins import MarkerCluster, FastMarkerCluster
from streamlit_folium import folium_static
import time


st.set_page_config(
    page_title="Карта лесных пожаров РФ",
    page_icon="🔥",
    layout="wide"
)


@st.cache_data
def load_data():
    """Загрузка данных с оптимизацией типов данных"""
    try:
        # Указываем типы данных для ускорения загрузки
        dtypes = {
            'type_id': 'int8',
            'lon': 'float32',
            'lat': 'float32'
        }
        
        df = pd.read_csv('лесные_пожары.csv', sep=';', dtype=dtypes)
        df['dt'] = pd.to_datetime(df['dt'], format='%Y-%m-%d')
        
        # Кэшируем часто используемые данные
        df['type_name_cat'] = df['type_name'].astype('category')
        
        return df
    except Exception as e:
        st.error(f"Ошибка загрузки: {e}")
        return pd.DataFrame()


def create_fast_map(df, region_name, max_points=1500):
    if df.empty:
        return None
    
    start_time = time.time()
    df_display = df[['lat', 'lon', 'type_name', 'dt']].copy()
    

    if len(df_display) > max_points:
        df_display = df_display.sample(max_points, random_state=42)
        st.info(f"📊 Для скорости показаны {max_points} случайных точек из {len(df)}")
    

    center_lat = df_display['lat'].mean()
    center_lon = df_display['lon'].mean()
    

    m = folium.Map(
        location=[center_lat, center_lon],
        zoom_start=4,
        tiles='CartoDB positron', 
        control_scale=True
    )
    
    from folium.plugins import FastMarkerCluster
    
    
    locations = list(zip(df_display['lat'].tolist(), df_display['lon'].tolist()))
    
    
    FastMarkerCluster(
        data=locations,
        name="Пожары",
        overlay=True
    ).add_to(m)
    
    # Добавляем легенду
    legend_html = '''
    <div style="position: fixed; bottom: 50px; left: 50px; width: 160px; 
                background: white; border: 2px solid grey; z-index: 9999; 
                padding: 10px; font-size: 11px; border-radius: 5px;">
        <b>🔥 Типы пожаров:</b><br>
        <span style="color:#ff0000">●</span> Лесной пожар<br>
        <span style="color:#ff9900">●</span> Природный пожар<br>
        <span style="color:#8b0000">●</span> Неконтр. пал<br>
        <span style="color:#228b22">●</span> Контр. пал
    </div>
    '''
    
    m.get_root().html.add_child(folium.Element(legend_html))
    
    # Добавляем легкий слой карты
    folium.TileLayer(
        'CartoDB positron',
        name='Светлая карта',
        overlay=False,
        control=True
    ).add_to(m)
    
    folium.TileLayer(
        'OpenStreetMap',
        name='Стандартная',
        overlay=False,
        control=True
    ).add_to(m)
    
    folium.LayerControl().add_to(m)
    
    elapsed_time = time.time() - start_time
    st.success(f"✅ Карта создана за {elapsed_time:.2f} сек")
    
    return m

def main():
    st.title("🔥 Карта лесных пожаров РФ")
    st.markdown("---")
    
    with st.spinner("Загрузка данных..."):
        df = load_data()
    
    if df.empty:
        return
    
    # Боковая панель
    with st.sidebar:
        st.header("⚡ Быстрые фильтры")
        
        # 1. Количество точек
        st.subheader("Количество точек")
        max_points = st.slider(
            "Максимум точек на карте:",
            min_value=500,
            max_value=3000,
            value=1500,
            step=500,
            help="Меньше точек = быстрее карта"
        )
        
        # 2. Типы пожаров
        st.subheader("Типы пожаров")
        show_all = st.checkbox("Показать все типы", value=True)
        
        if not show_all:
            types = st.multiselect(
                "Выберите типы:",
                options=df['type_name'].unique(),
                default=['Лесной пожар']
            )
            df = df[df['type_name'].isin(types)]
        
        # 3. Период
        st.subheader("Период")
        col1, col2 = st.columns(2)
        with col1:
            start_date = st.date_input(
                "С",
                value=df['dt'].min().date()
            )
        with col2:
            end_date = st.date_input(
                "По",
                value=df['dt'].max().date()
            )
        
        # Фильтрация по дате
        df = df[(df['dt'] >= pd.Timestamp(start_date)) & 
                (df['dt'] <= pd.Timestamp(end_date) + pd.Timedelta(days=1))]
    
    # Статистика
    st.subheader(f"📊 Данные для отображения: {len(df)} точек")
    
    if len(df) > 0:
        # Быстрая карта
        with st.spinner(f"Создание карты из {min(len(df), max_points)} точек..."):
            fire_map = create_fast_map(df, "Все регионы", max_points)
            if fire_map:
                folium_static(fire_map, width=1100, height=600)
        
        # Быстрая статистика
        col1, col2 = st.columns(2)
        with col1:
            st.subheader("Распределение по типам")
            type_counts = df['type_name'].value_counts().head(10)
            st.bar_chart(type_counts)
        
        with col2:
            st.subheader("Топ-10 записей")
            st.dataframe(df[['dt', 'type_name', 'lat', 'lon']].head(10))
    
    else:
        st.warning("Нет данных для отображения")

if __name__ == "__main__":
    main()