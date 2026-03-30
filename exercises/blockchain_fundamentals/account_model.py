from dataclasses import dataclass
#dataclass 是 Python 3.7 引入的一个装饰器，用于简化类的定义，
# 自动生成一些常用方法，如 __init__、__repr__ 和 __eq__ 等，
# 使得代码更加简洁和易读。在这个例子中，Transaction 类被定义为一个数据类，
# 包含 sender、receiver 和 amount 三个字段，用于表示一笔交易的信息。

@dataclass
class Transaction:
    sender: str
    receiver: str
    amount: float


class AccountLedger:#这个练习将完成以下功能：
    # 在 Python 中创建一个 AccountLedger 类，
    # 管理账户余额和交易历史，
    # 提供方法来创建账户、应用交易并打印当前余额和交易历史。    
    def __init__(self, initial_balances):
        self.balances = initial_balances.copy()#初始化账户余额，使用 copy() 方法确保传入的初始余额字典不会被修改（浅拷贝）
        self.transaction_history = []#初始化交易历史列表

    def create_account(self, account_name, initial_balance=0.0):
        if account_name in self.balances:
            raise ValueError(f"account '{account_name}' already exists")
        self.balances[account_name] = float(initial_balance)

    def apply_transaction(self, transaction):
        if transaction.amount <= 0:
            raise ValueError("transaction amount must be positive")

        if transaction.sender not in self.balances:
            raise ValueError(f"sender '{transaction.sender}' does not exist")

        if transaction.receiver not in self.balances:
            raise ValueError(f"receiver '{transaction.receiver}' does not exist")

        if self.balances[transaction.sender] < transaction.amount:
            raise ValueError(
                f"insufficient balance: {transaction.sender} has {self.balances[transaction.sender]}"
            )

        sender_before = self.balances[transaction.sender]
        receiver_before = self.balances[transaction.receiver]

        self.balances[transaction.sender] -= transaction.amount
        self.balances[transaction.receiver] += transaction.amount

        record = {
            "transaction": transaction,
            "sender_before": sender_before,
            "sender_after": self.balances[transaction.sender],
            "receiver_before": receiver_before,
            "receiver_after": self.balances[transaction.receiver],
        }
        self.transaction_history.append(record)
        return record

    def print_balances(self):
        print("Current balances:")
        for account, balance in sorted(self.balances.items()):
            print(f"- {account}: {balance:.2f}")

    def print_transaction_history(self):
        print("Transaction history:")
        for index, record in enumerate(self.transaction_history, start=1):#下标从1开始  
            tx = record["transaction"]
            print(f"{index}. {tx.sender} -> {tx.receiver}: {tx.amount:.2f}")
            print(
                f"   {tx.sender}: {record['sender_before']:.2f} -> {record['sender_after']:.2f}"
            )
            print(
                f"   {tx.receiver}: {record['receiver_before']:.2f} -> {record['receiver_after']:.2f}"
            )


if __name__ == "__main__":
    ledger = AccountLedger(
        {
            "Alice": 100.0,
            "Bob": 60.0,
            "Charlie": 20.0,
        }
    )

    print("Initial state")
    ledger.print_balances()

    transactions = [
        Transaction("Alice", "Bob", 15.0),
        Transaction("Bob", "Charlie", 12.5),
        Transaction("Charlie", "Alice", 5.0),
    ]

    for tx in transactions:
        print(f"\nApplying transaction: {tx.sender} -> {tx.receiver}: {tx.amount:.2f}")
        record = ledger.apply_transaction(tx)
        print(
            f"{tx.sender}: {record['sender_before']:.2f} -> {record['sender_after']:.2f}"
        )
        print(
            f"{tx.receiver}: {record['receiver_before']:.2f} -> {record['receiver_after']:.2f}"
        )

    print()
    ledger.print_balances()
    print()
    ledger.print_transaction_history()
