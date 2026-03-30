import hashlib

# 这个练习将完成以下功能：
# 在 Python 中创建一个 MerkleTree 类，
# 接受一个交易列表并构建 Merkle 树，
# 计算并存储 Merkle 根，
# 提供一个方法来生成给定交易的 Merkle 证明，


def sha256_hex(value):#计算输入字符串的 SHA-256 哈希值，并以十六进制格式返回
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


class MerkleTree:
    def __init__(self, transactions):
        if not transactions:
            raise ValueError("transactions must not be empty")

        self.transactions = transactions
        self.leaves = [sha256_hex(tx) for tx in transactions] #将每个交易转换为其 SHA-256 哈希值，作为 Merkle 树的叶节点
        self.levels = self._build_levels(self.leaves)#构建 Merkle 树的层级结构，从叶节点开始逐层计算父节点的哈希值，直到达到根节点
        self.root_hash = self.levels[-1][0]#存储 Merkle 树的根哈希值，即最后一层的第一个元素，代表整个树的摘要信息

    def _build_levels(self, leaves):
        levels = [leaves[:]]#初始化层级列表，第一层是叶节点的哈希值列表，使用切片复制确保原始列表不被修改
        current_level = leaves[:]#当前层级初始化为叶节点的哈希值列表，使用切片复制确保原始列表不被修改

        while len(current_level) > 1:#当当前层级的节点数大于1时，继续构建下一层
            next_level = []
            for i in range(0, len(current_level), 2):#以步长2遍历当前层级的节点，处理每对节点
                left = current_level[i]
                right = current_level[i + 1] if i + 1 < len(current_level) else left#如果当前节点是最后一个且没有右兄弟，则将右兄弟设置为左兄弟（即重复最后一个节点），以确保每对节点都有两个元素
                next_level.append(sha256_hex(left + right))#将左节点和右节点的哈希值连接起来，计算它们的 SHA-256 哈希值，并将结果添加到下一层级的列表中
            levels.append(next_level)
            current_level = next_level

        return levels

    def get_proof(self, transaction):#生成给定交易的 Merkle 证明，证明包含了从该交易到根节点的路径上所有兄弟节点的哈希值和位置（左或右），以便验证该交易是否包含在 Merkle 树中
        #为何要做异常： 防止用户请求一个不在树中的交易的证明，这样可以避免无效的证明生成，并提供明确的错误信息，帮助用户理解问题所在
        try:
            index = self.transactions.index(transaction)
        except ValueError as exc:
            raise ValueError("transaction not found in tree") from exc

        proof = []
        current_index = index

        for level in self.levels[:-1]:#遍历 Merkle 树的每一层（除了最后一层，即根节点所在的层），根据当前节点的索引计算其兄弟节点的索引，并将兄弟节点的哈希值和位置添加到证明列表中，最后返回完整的证明
            is_right_node = current_index % 2 == 1#判断当前节点是否是右节点，如果索引是奇数，则说明它是右节点；如果索引是偶数，则说明它是左节点
            sibling_index = current_index - 1 if is_right_node else current_index + 1#计算兄弟节点的索引，如果当前节点是右节点，则兄弟节点的索引是当前索引减1；如果当前节点是左节点，则兄弟节点的索引是当前索引加1

            if sibling_index >= len(level):#如果兄弟节点的索引超出当前层级的范围，说明当前节点没有兄弟节点（即它是最后一个节点），在这种情况下，我们将兄弟节点的哈希值设置为当前节点的哈希值，以确保证明的完整性
                sibling_hash = level[current_index]
            else:
                sibling_hash = level[sibling_index]

            proof.append(#将兄弟节点的哈希值和位置添加到证明列表中，位置指示了兄弟节点是左节点还是右节点，这对于验证过程中正确地组合哈希值非常重要
                {
                    "position": "left" if is_right_node else "right",
                    "hash": sibling_hash,
                }
            )
            current_index //= 2#将当前节点的索引除以2，向上移动到父节点的索引，为下一层级的迭代做准备

        return proof

    @staticmethod
    def verify_proof(transaction, proof, expected_root):
        current_hash = sha256_hex(transaction)

        for step in proof:
            sibling_hash = step["hash"]
            if step["position"] == "left":#根据兄弟节点的位置（左或右）正确地组合当前哈希值和兄弟节点的哈希值，以计算父节点的哈希值，最终得到根节点的哈希值，并与预期的根哈希值进行比较，以验证交易是否包含在 Merkle 树中
                current_hash = sha256_hex(sibling_hash + current_hash)
            else:
                current_hash = sha256_hex(current_hash + sibling_hash)

        return current_hash == expected_root


if __name__ == "__main__":
    #这里展示了区块链注重交易过程而不关注结果的特点。
    transactions = [
        "Alice -> Bob: 2 BTC",
        "Bob -> Charlie: 1 BTC",
        "Charlie -> Dave: 0.5 BTC",
        "Dave -> Eve: 0.25 BTC",
        "Eve -> Frank: 0.1 BTC",
    ]

    tree = MerkleTree(transactions)#创建一个 MerkleTree 实例，传入交易列表，构建 Merkle 树并计算根哈希值
    target_tx = transactions[2]#选择一个交易验证
    proof = tree.get_proof(target_tx)
    is_valid = MerkleTree.verify_proof(target_tx, proof, tree.root_hash)

    print("Transactions:")
    for tx in transactions:
        print(f"- {tx}")

    print(f"\nMerkle root: {tree.root_hash}")
    print(f"Target transaction: {target_tx}")
    print("Proof:")
    for step in proof:
        print(step)

    print(f"\nProof valid: {is_valid}")
