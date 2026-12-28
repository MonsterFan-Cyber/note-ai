def view(path):
    import netron
    address = netron.serve(str(path), address=('127.0.0.1', 0), browse=False)
    print('Local viewer: http://%s:%d/ Ctrl+C to stop. Check graph in browser.' % address, flush=True)
    try:
        netron.wait()
    finally:
        netron.stop(address)
