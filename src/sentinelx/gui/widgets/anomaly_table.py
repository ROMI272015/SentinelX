"""Anomaly table model with severity coloring."""
from PySide6.QtCore import QAbstractTableModel, Qt, QModelIndex
from PySide6.QtGui import QColor, QBrush

class AnomalyTableModel(QAbstractTableModel):
    """Table model for the anomaly list — newest first, severity colored."""
    COLUMNS = ["Time", "Severity", "Type", "Process", "Description"]
    SEVERITY_COLORS = {
        "critical": QColor("#ff5555"),
        "high": QColor("#ff5555"),
        "medium": QColor("#ffb86c"),
        "low": QColor("#50fa7b"),
    }

    def __init__(self, max_rows: int = 100):
        super().__init__()
        self._data = []
        self._max_rows = max_rows

    def rowCount(self, parent=QModelIndex()):
        return len(self._data)

    def columnCount(self, parent=QModelIndex()):
        return len(self.COLUMNS)

    def headerData(self, section, orientation, role=Qt.DisplayRole):
        if orientation == Qt.Horizontal and role == Qt.DisplayRole:
            return self.COLUMNS[section]
        return super().headerData(section, orientation, role)

    def data(self, index, role=Qt.DisplayRole):
        if not index.isValid():
            return None
        row = self._data[index.row()]
        col = index.column()

        if role == Qt.DisplayRole:
            if col == 0:
                return row.get("timestamp", "")
            elif col == 1:
                return row.get("severity", "").upper()
            elif col == 2:
                return row.get("type", "").replace("_", " ").title()
            elif col == 3:
                return row.get("process", "")
            elif col == 4:
                return row.get("description", "")
        elif role == Qt.ForegroundRole and col == 1:
            severity = row.get("severity", "").lower()
            return QBrush(self.SEVERITY_COLORS.get(severity, QColor("#f8f8f2")))
        elif role == Qt.TextAlignmentRole:
            return Qt.AlignLeft | Qt.AlignVCenter
        return None

    def add_anomaly(self, anomaly: dict):
        self.beginInsertRows(QModelIndex(), 0, 0)
        self._data.insert(0, anomaly)  # Newest first
        # Enforce max rows cap: remove oldest if over limit
        if len(self._data) > self._max_rows:
            self._data.pop()  # Remove the oldest (last element)
        self.endInsertRows()

    def clear(self):
        self.beginResetModel()
        self._data.clear()
        self.endResetModel()

    def get_anomaly(self, row: int) -> dict:
        if 0 <= row < len(self._data):
            return self._data[row]
        return {}
