class Rejected(ValueError):
    def __init__(self, code, offset):
        self.code = code
        self.offset = offset
        super().__init__(f'{code} at wire byte {offset}')
