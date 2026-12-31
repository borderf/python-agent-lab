def parse_count(raw):
    try:
        n = int(raw)
    except ValueError as e:
        print("输入不是整数，按 0 处理：", e)
        n = 0
    else:
        print("只有 try 没抛异常是才走这里")
        n = n * 2
    finally:
        print("不管前面怎么样，finally 一定执行（return 之前也会执行）")
    return n

if __name__ == "__main__":
    parse_count("12a")