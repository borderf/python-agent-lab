from fastapi import FastAPI, Query

app = FastAPI()


@app.get("/hello")
def hello(name: str = "新同学"):
    return {"message": f"你好，{name}"}


@app.get("/events")
def events(budget: int = Query(100, ge=0)):
    rows = [{"title": "观鸟", "price": 0}, {"title": "蓝晒", "price": 39}]
    return [row for row in rows if row["price"] <= budget]
