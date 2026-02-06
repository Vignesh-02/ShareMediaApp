import uvicorn

if __name__ == "__main__":
    # inside app/app run app function
    # 0.0.0.0  run it on any available domain - localhost and private ip
    uvicorn.run("app.app:app", host="0.0.0.0", port=8000, reload=True)

