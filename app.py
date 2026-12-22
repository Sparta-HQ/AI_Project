import pandas as pd
import streamlit as st
from parser import parse_lead
from notifier import send_max_notification

st.set_page_config(page_title="ИИ-Анализатор заявок", page_icon="🤖", layout="wide")

st.title("🤖 ИИ-Анализатор входящих заявок")
st.caption("Приём хаотичных сообщений и таблиц → структурирование через GigaChat (JSON) → мгновенные алерты в MAX.")

tab1, tab2 = st.tabs(["📝 Одна заявка", "📊 Загрузка таблицы (Excel / CSV)"])

# --- ВКЛАДКА 1: Одиночная заявка ---
with tab1:
    col1, col2 = st.columns(2)
    with col1:
        st.subheader("1. Входящее сообщение клиента")
        default_text = (
            "Добрый день! Меня зовут Марина, у нас студия маникюра в Москве. "
            "Хотим сделать сайт и подключить онлайн-запись, бюджет до 60 000 руб. "
            "Не горит, но желательно к следующему месяцу. Мой номер 8 (903) 123-45-67."
        )
        raw_text = st.text_area("Вставьте текст заявки:", value=default_text, height=200)
        auto_send_max = st.checkbox("📲 Сразу отправить карточку заявки в MAX", value=True)
        analyze_btn = st.button("🚀 Разобрать заявку", type="primary", use_container_width=True)

    with col2:
        st.subheader("2. Результат анализа")
        if analyze_btn:
            if not raw_text.strip():
                st.warning("Пожалуйста, введите текст заявки.")
            else:
                with st.spinner("ИИ анализирует заявку..."):
                    try:
                        data = parse_lead(raw_text)
                        st.success("Заявка успешно обработана!")

                        m1, m2, m3 = st.columns(3)
                        m1.metric("Клиент", data.get("client_name") or "Не указано")
                        m2.metric("Бюджет", data.get("budget") or "Не указан")
                        m3.metric("Срочность", data.get("urgency") or "—")

                        df = pd.DataFrame([data])
                        st.dataframe(df, use_container_width=True, hide_index=True)

                        if auto_send_max:
                            ok, msg = send_max_notification(data)
                            if ok:
                                st.info(f"✅ {msg}")
                            else:
                                st.warning(f"⚠️ {msg}")

                        with st.expander("Посмотреть чистый JSON (для интеграции с CRM)"):
                            st.json(data)

                        csv = df.to_csv(index=False).encode("utf-8-sig")
                        st.download_button(
                            label="📥 Скачать таблицу (CSV)",
                            data=csv,
                            file_name="parsed_lead.csv",
                            mime="text/csv",
                        )
                    except Exception as e:
                        st.error(f"Ошибка при разборе: {e}")

# --- ВКЛАДКА 2: Пакетная обработка таблицы ---
with tab2:
    st.subheader("Пакетный разбор заявок из файла")
    uploaded_file = st.file_uploader("Загрузите файл Excel (.xlsx) или CSV (.csv)", type=["xlsx", "csv"])

    if uploaded_file is not None:
        df_input = pd.read_csv(uploaded_file) if uploaded_file.name.endswith(".csv") else pd.read_excel(uploaded_file)
        st.write("Предпросмотр загруженного файла:")
        st.dataframe(df_input.head(5), use_container_width=True)

        text_column = st.selectbox("Выберите столбец с текстом заявок:", df_input.columns)
        notify_urgent_only = st.checkbox("🔥 Отправлять в MAX только срочные заявки (Высокая срочность)", value=True)

        if st.button("⚡ Разобрать все заявки из таблицы", type="primary"):
            results = []
            sent_count = 0
            progress = st.progress(0)
            total = len(df_input)

            for idx, row in df_input.iterrows():
                raw_msg = str(row[text_column])
                try:
                    parsed = parse_lead(raw_msg)
                    if notify_urgent_only and str(parsed.get("urgency", "")).lower() == "высокая":
                        ok, _ = send_max_notification(parsed)
                        if ok:
                            sent_count += 1
                except Exception as e:
                    parsed = {"summary": f"Ошибка: {e}"}
                results.append(parsed)
                progress.progress((idx + 1) / total)

            df_result = pd.DataFrame(results)
            st.success(f"Готово! Обработано заявок: {len(df_result)}. Отправлено срочных в MAX: {sent_count}.")
            st.dataframe(df_result, use_container_width=True)

            csv_all = df_result.to_csv(index=False).encode("utf-8-sig")
            st.download_button(
                label="📥 Скачать всю обработанную базу (CSV)",
                data=csv_all,
                file_name="all_parsed_leads.csv",
                mime="text/csv",
            )
