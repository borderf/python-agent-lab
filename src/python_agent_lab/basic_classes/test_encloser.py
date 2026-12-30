if __name__ == "__main__":
    funcs = [lambda: i for i in range(3)]
    print([fn() for fn in funcs])

    fixed = [lambda i=i: i for i in range(3)]
    print([fn() for fn in fixed])
