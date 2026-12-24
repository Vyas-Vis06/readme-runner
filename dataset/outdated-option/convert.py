import argparse

parser = argparse.ArgumentParser()
parser.add_argument("km", type=float)
parser.add_argument("--log-level", default="info")  # replaced --verbose
print(parser.parse_args().km * 0.621371)
