# src/sentinelx/gui/widgets/data_table.py
"""Generic table model used by the data page tabs (plan Task 5)."""
from PySide6.QtCore import QAbstractTableModel, QModelIndex, Qt


class DataTableModel(QAbstractTableModel):
    """A generic list-of-lists table model with reset/append primitives."""

    def __init__(self, columns, data=None):
        super().__init__()
        self._columns = list(columns)
        self._data = list(data) if data else []

    def rowCount(self, parent=QModelIndex()):
        return len(self._data)

    def columnCount(self, parent=QModelIndex()):
        return len(self._columns)

    def headerData(self, section, orientation, role=Qt.DisplayRole):
        if orientation == Qt.Horizontal and role == Qt.DisplayRole:
            return self._columns[section]
        return None

    def data(self, index, role=Qt.DisplayRole):
        if not index.isValid():
            return None
        row = self._data[index.row()]
        col = index.column()
        if role == Qt.DisplayRole:
            return row[col] if col < len(row) else ""
        if role == Qt.TextAlignmentRole:
            return int(Qt.AlignLeft | Qt.AlignVCenter)
        return None

    def set_data(self, data):
        self.beginResetModel()
        self._data = list(data)
        self.endResetModel()

    def append_row(self, row):
        self.beginInsertRows(QModelIndex(), len(self._data), len(self._data))
        self._data.append(row)
        self.endInsertRows()
