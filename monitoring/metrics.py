from prometheus_client import Counter, Histogram, start_http_server
import threading

TRADE_COMMANDS = Counter(
    'trade_commands_total',
    'Total trade commands processed',
    ['action', 'status']
)

ORDER_DURATION = Histogram(
    'order_execution_seconds',
    'Time spent placing main order + SL/TP'
)

def start_metrics_server():
    def run():
        start_http_server(8001)
    thread = threading.Thread(target=run, daemon=True)
    thread.start()
