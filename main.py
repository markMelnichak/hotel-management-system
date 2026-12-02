"""Запуск: python main.py [--port 5000] [--no-browser]"""
import sys

from hotel.app import ПриложениеУправленияОтелем

if __name__ == "__main__":
    ПриложениеУправленияОтелем.main(sys.argv[1:])
