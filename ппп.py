import pandas as pd
import matplotlib.pyplot as plt
from google.colab import files
from io import BytesIO

# 1. Загрузите исходный CSV в Google Colab.
uploaded = files.upload()
filename = next(iter(uploaded))
df = pd.read_csv(BytesIO(uploaded[filename]), sep=";", encoding="utf-8-sig")

# 2. Подготовим данные. Даты группируем по московскому времени.
df = df.drop_duplicates(subset=["channel_id", "message_id"]).copy()
df["date"] = pd.to_datetime(df["date"], utc=True).dt.tz_convert("Europe/Moscow")

# MediaMessage — строка без текста. Несколько таких строк могут
# относиться к одному альбому и содержать одинаковые счётчики просмотров.
text = df["message"].fillna("").str.strip()
posts = df.loc[text.ne("") & text.ne("MediaMessage")].copy()

print(f"Период: {df['date'].min():%d.%m.%Y} — {df['date'].max():%d.%m.%Y}")
print(f"Уникальных сообщений: {len(df)}")
print(f"Строк MediaMessage: {text.eq('MediaMessage').sum()}")
print(f"Сообщений с текстом: {len(posts)}")

# 3. Посчитаем метрики для сообщений с текстом.
metrics = posts[["views", "reactions_total", "forwards"]].rename(columns={
    "views": "Просмотры",
    "reactions_total": "Реакции",
    "forwards": "Пересылки",
})
summary = metrics.agg(["sum", "mean", "median"]).rename(index={
    "sum": "Всего",
    "mean": "Среднее на сообщение",
    "median": "Медиана на сообщение",
})
display(summary.round(2))

# Частоты считаем по суммарным счётчикам. Просмотры могут
# включать повторные просмотры одним и тем же человеком.
views = posts["views"].sum()
if views > 0:
    print(f"Реакций на 100 просмотров: {100 * posts['reactions_total'].sum() / views:.2f}")
    print(f"Пересылок на 100 просмотров: {100 * posts['forwards'].sum() / views:.2f}")

# 4. Сгруппируем сообщения по месяцу публикации.
monthly = (
    posts.groupby(posts["date"].dt.strftime("%Y-%m"))
    .agg(
        messages=("message_id", "size"),
        median_views=("views", "median"),
    )
    .sort_index()
)

# 5. Построим два графика и сохраним их в один PNG.
fig, axes = plt.subplots(
    2, 1, figsize=(12, 7), sharex=True, layout="constrained"
)

charts = [
    ("messages", "Количество сообщений с текстом", "#176D71"),
    ("median_views", "Медиана просмотров на сообщение с текстом", "#345388"),
]

for ax, (column, title, color) in zip(axes, charts):
    values = monthly[column]
    bars = ax.bar(monthly.index, values, color=color, width=0.7)
    ax.bar_label(bars, labels=[f"{v:g}" for v in values], padding=3, fontsize=9)
    ax.set_title(title, loc="left", fontweight="bold")
    ax.set_ylim(0, values.max() * 1.2)
    ax.spines[["top", "right"]].set_visible(False)
    ax.set_axisbelow(True)
    ax.grid(axis="y", alpha=0.2)

axes[-1].tick_params(axis="x", rotation=45)
axes[-1].set_xlabel("Месяц публикации")
fig.suptitle("Telegram-канал МосУ МВД России имени В. Я. Кикотя", fontsize=16)
fig.text(
    0.01, -0.04,
    "Февраль 2025 и апрель 2026 представлены частично. "
    "Просмотры зафиксированы на момент выгрузки.",
    fontsize=9,
)

output_file = "grafiki_mosu_mvd.png"
fig.savefig(output_file, dpi=200, bbox_inches="tight")
plt.show()
files.download(output_file)
