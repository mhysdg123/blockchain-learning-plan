#这个练习将完成一下功能：
# 在 Python 中创建第一个 Block 类，
# 包含 index、timestamp、data、prev_hash、hash，
# Block 类可打印并显示 hash
#上述参数解释
# index：区块在区块链中的位置
# timestamp：区块创建的时间戳
# data：区块包含的数据
# prev_hash：前一个区块的哈希值
# hash：当前区块的哈希值，通常是通过对区块内容进行哈希计算得到的

import hashlib
import time

class Block:

    def __init__(self, index, data, prev_hash, timestamp=None):
        self.index = index
        self.timestamp = timestamp or time.time() #如果没有提供时间戳，则使用当前时间
        self.data = data
        self.prev_hash = prev_hash
        self.hash = self.calculate_hash()
        
    def calculate_hash(self):#计算区块的哈希值，通常是通过对区块内容进行哈希计算得到的
        block_string = f"{self.index}{self.timestamp}{self.data}{self.prev_hash}"
        return hashlib.sha256(block_string.encode()).hexdigest()
    def __str__(self):
        return f"Block(index={self.index}, timestamp={self.timestamp}, data={self.data}, prev_hash={self.prev_hash}, hash={self.hash})"
#测试代码
if __name__ == "__main__":
    genesis_block = Block(0, "Genesis Block", "0")
    print(genesis_block)