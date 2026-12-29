import ast, operator, os
import requests
from ..domain.models import Skill

OPS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul,
       ast.Div: operator.truediv, ast.Mod: operator.mod, ast.USub: operator.neg}

def calculate(expression):
    def walk(node):
        if isinstance(node, ast.Constant) and type(node.value) in (int, float):
            return node.value
        if isinstance(node, ast.BinOp):
            return OPS[type(node.op)](walk(node.left), walk(node.right))
        if isinstance(node, ast.UnaryOp):
            return OPS[type(node.op)](walk(node.operand))
        raise ValueError("unsupported expression")
    return str(walk(ast.parse(expression, mode="eval").body))

def weather():
    params = {"latitude": os.getenv("CITY_LAT", "14.6760"), "longitude": os.getenv("CITY_LON", "121.0437"),
              "current": "temperature_2m,precipitation", "daily": "precipitation_probability_max",
              "timezone": "auto", "forecast_days": 1}
    return str(requests.get("https://api.open-meteo.com/v1/forecast", params=params, timeout=10).json())

def convert(amount, source, target):
    data = requests.get(f"https://open.er-api.com/v6/latest/{source.upper()}", timeout=10).json()
    return f"{float(amount) * data['rates'][target.upper()]:.2f} {target.upper()}"

def search(query):
    from ddgs import DDGS
    return str(DDGS().text(query, max_results=5))

def build(repo):
    def briefing():
        return f"Weather: {weather()} Reminders: {repo.list('reminder')} Tasks: {repo.list('task')}"

    return [Skill("daily_briefing", "Weather, reminders, deadlines and tasks", briefing),
            Skill("weather", "Current local weather", weather),
            Skill("web_search", "Look up current information", search, {"query": "search terms"}),
            Skill("calculate", "Arithmetic", calculate, {"expression": "e.g. 12*(3+4)"}),
            Skill("convert_currency", "Convert money", convert,
                  {"amount": "number", "source": "code like USD", "target": "code like PHP"})]
