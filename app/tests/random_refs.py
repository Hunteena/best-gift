import random
import string


def random_user_reference():
    return "".join(random.choices(string.ascii_letters + string.digits, k=10))
