from multiprocessing import Process

def work():
    print("子进程")

if __name__ == "__main__":
    p = Process(target=work)
    p.start()

    p.join()
