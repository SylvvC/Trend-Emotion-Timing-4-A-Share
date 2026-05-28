import akshare as ak
import time

# 模拟 framework 会用的参数：365 天，前复权，日线
df = ak.stock_zh_a_hist(
    symbol="000001",
    period="daily",
    start_date="20250526",
    end_date="20260526",
    adjust="qfq"
)
print(df.shape)
print(df.head())