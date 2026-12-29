class UserConflict(Exception):
    pass


class UserAlreadyExist(UserConflict):
    def __init__(self):
        super().__init__("User already exists.")


class PhoneAlreadyExists(UserConflict):
    def __init__(self):
        super().__init__("Phone number already exists.")


class PassportAlreadyExists(UserConflict):
    def __init__(self):
        super().__init__("Passport already exists.")
