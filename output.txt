#include <iostream>
#include <vector>
#include <string>
#include <iomanip>
#include <windows.h>
using namespace std;

// 设置控制台为UTF-8编码，支持中文显示
void setConsoleUTF8() {
    system("chcp 65001 > nul");
    SetConsoleOutputCP(CP_UTF8);
    SetConsoleCP(CP_UTF8);
}

// 内存块结构体，表示内存中的一个分区
struct MemBlock {
    int id;         // 分区ID
    int start;      // 起始地址
    int size;       // 分区大小(KB)
    bool used;      // 是否被占用
    string pcbName; // 占用的进程名
};

// 进程控制块(PCB)结构体
struct PCB {
    string name;    // 进程名
    int size;       // 进程大小(KB)
    int priority;   // 优先级(1-10，10最高)
    int memStart;   // 内存起始地址
    int memId;      // 内存分区ID
    bool isAlive;   // 进程是否存活
};

vector<MemBlock> memBlocks;  // 内存分区列表
vector<PCB> pcbList;         // 进程控制块列表
int nextMemId = 1;           // 下一个内存分区ID

// 初始化内存，创建一个大的空闲分区
void initMemory(int totalSize) {
    MemBlock initialBlock;
    initialBlock.id = nextMemId++;
    initialBlock.start = 0;
    initialBlock.size = totalSize;
    initialBlock.used = false;
    initialBlock.pcbName = "";
    memBlocks.push_back(initialBlock);
    cout << "内存初始化完成，总大小：" << totalSize << "KB\n";
}

// 分配一个空白PCB
PCB allocateBlankPCB() {
    PCB blankPCB;
    blankPCB.name = "";
    blankPCB.size = 0;
    blankPCB.priority = 0;
    blankPCB.memStart = -1;
    blankPCB.memId = -1;
    blankPCB.isAlive = false;
    return blankPCB;
}

// 分配内存（首次适应算法）
int allocateMemory(int requiredSize, int &allocatedStartAddr) {
    // 遍历所有内存分区
    for (int i = 0; i < memBlocks.size(); i++) {
        // 找到第一个足够大的空闲分区
        if (!memBlocks[i].used && memBlocks[i].size >= requiredSize) {
            allocatedStartAddr = memBlocks[i].start;
            memBlocks[i].used = true;

            // 如果分区大小大于所需大小，进行分割
            if (memBlocks[i].size > requiredSize) {
                MemBlock newBlock;
                newBlock.id = nextMemId++;
                newBlock.start = memBlocks[i].start + requiredSize;
                newBlock.size = memBlocks[i].size - requiredSize;
                newBlock.used = false;
                newBlock.pcbName = "";
                memBlocks.insert(memBlocks.begin() + i + 1, newBlock);
                memBlocks[i].size = requiredSize;
            }
            return memBlocks[i].id;  // 返回分配的内存分区ID
        }
    }
    return -1;  // 内存不足，分配失败
}

// 初始化PCB信息
void initPCB(PCB &pcb, const string &name, int size, int priority, int memStart, int memId) {
    pcb.name = name;
    pcb.size = size;
    pcb.priority = priority;
    pcb.memStart = memStart;
    pcb.memId = memId;
    pcb.isAlive = true;
}

// 将进程添加到就绪队列
void addToReadyQueue(const PCB &pcb) {
    pcbList.push_back(pcb);
    // 更新内存分区信息，标记被哪个进程占用
    for (auto &block : memBlocks) {
        if (block.id == pcb.memId) {
            block.pcbName = pcb.name;
            break;
        }
    }
}

// 创建新进程
void createProcess() {
    cout << "\n===== 创建新进程 =====\n";
    // 申请空白PCB
    PCB newPCB = allocateBlankPCB();
    cout << "已申请空白PCB（初始状态：未激活）\n";

    // 获取用户输入的进程信息
    string name;
    int size, priority;
    cout << "请输入进程名："; cin >> name;
    cout << "请输入进程大小(KB)："; cin >> size;
    cout << "请输入进程优先级(1-10，10最高)："; cin >> priority;

    // 分配内存
    int allocatedStartAddr;
    int memBlockId = allocateMemory(size, allocatedStartAddr);
    if (memBlockId == -1) {
        cout << "2：内存分配失败！内存不足，进程创建中止。\n";
        return;
    }
    cout << "内存分配成功！起始地址：" << allocatedStartAddr 
         << "KB，分区ID：" << memBlockId << "\n";

    // 初始化PCB
    initPCB(newPCB, name, size, priority, allocatedStartAddr, memBlockId);
    cout << "PCB初始化完成！进程名：" << newPCB.name 
         << "，优先级：" << newPCB.priority << "\n";

    // 加入就绪队列
    addToReadyQueue(newPCB);
    cout << "进程已加入就绪队列，创建成功！\n";
}

// 显示所有进程的PCB信息
void showPCB() {
    cout << "\n===== 进程控制块(PCB)列表 =====\n";
    cout << left << setw(10) << "进程名" 
         << setw(10) << "大小(KB)" 
         << setw(10) << "优先级" 
         << setw(12) << "内存起始地址" 
         << setw(10) << "内存分区ID" 
         << setw(10) << "状态" << endl;

    bool hasAlivePCB = false;
    for (const auto &pcb : pcbList) {
        if (pcb.isAlive) {
            hasAlivePCB = true;
            cout << left << setw(10) << pcb.name
                 << setw(10) << pcb.size
                 << setw(10) << pcb.priority
                 << setw(12) << pcb.memStart
                 << setw(10) << pcb.memId
                 << setw(10) << "运行中" << endl;
        }
    }
    if (!hasAlivePCB) cout << "当前无存活进程！\n";
}

// 显示内存分配状态（文字+图形化）
void showMemory() {
    cout << "\n===== 内存分配状态 =====\n";
    cout << left << setw(5) << "ID" 
         << setw(10) << "起始地址" 
         << setw(10) << "大小(KB)" 
         << setw(10) << "状态" 
         << setw(10) << "占用进程" << endl;

    // 显示所有内存分区的详细信息
    for (const auto &block : memBlocks) {
        cout << left << setw(5) << block.id
             << setw(10) << block.start
             << setw(10) << block.size
             << setw(10) << (block.used ? "占用" : "空闲")
             << setw(10) << (block.used ? block.pcbName : "-") << endl;
    }

    // 计算总内存大小：找到最后一个块的结束地址
    int totalSize = 0;
    if (!memBlocks.empty()) {
        const MemBlock& lastBlock = memBlocks.back();
        totalSize = lastBlock.start + lastBlock.size;
    }
    cout << "\n计算出的总内存大小：" << totalSize << "KB\n";

    // 图形化展示内存（■=占用，□=空闲）
    cout << "\n【内存图形化展示】（每格代表1KB）\n";
    vector<string> memoryGraph(totalSize, "□"); // 创建覆盖整个内存的数组

    // 标记所有占用的内存区域
    for (const auto &block : memBlocks) {
        if (block.used) {
            for (int i = block.start; i < block.start + block.size; i++) {
                if (i < totalSize) { // 防止数组越界
                    memoryGraph[i] = "■";
                }
            }
        }
    }

    // 打印图形（每32KB换行）
    for (int i = 0; i < totalSize; i++) {
        cout << memoryGraph[i];
        if ((i + 1) % 32 == 0) {
            int startAddr = i - 31;
            int endAddr = i;
            cout << "  " << startAddr << "~" << endAddr << "KB\n";
        }
    }
    // 处理最后一行未满32KB的情况
    if (totalSize % 32 != 0) {
        int startAddr = (totalSize / 32) * 32;
        int endAddr = totalSize - 1;
        cout << "  " << startAddr << "~" << endAddr << "KB\n";
    }
}

// 撤销进程（按优先级从高到低）
void destroyProcess() {
    cout << "\n===== 撤销进程 =====\n";
    int maxPriority = -1;
    int targetIndex = -1;

    // 找到优先级最高的存活进程
    for (int i = 0; i < pcbList.size(); i++) {
        if (pcbList[i].isAlive && pcbList[i].priority > maxPriority) {
            maxPriority = pcbList[i].priority;
            targetIndex = i;
        }
    }

    if (targetIndex == -1) {
        cout << "当前无存活进程可撤销！\n";
        return;
    }

    PCB &targetPCB = pcbList[targetIndex];
    cout << "即将撤销进程：" << targetPCB.name 
         << "（优先级：" << targetPCB.priority << "）\n";
    targetPCB.isAlive = false;

    // 释放进程占用的内存
    int targetMemId = targetPCB.memId;
    for (int i = 0; i < memBlocks.size(); i++) {
        if (memBlocks[i].id == targetMemId) {
            memBlocks[i].used = false;
            memBlocks[i].pcbName = "";
            cout << "已释放内存分区ID：" << targetMemId 
                 << "（起始地址：" << memBlocks[i].start << "KB）\n";

            // 合并相邻的空闲分区
            if (i > 0 && !memBlocks[i - 1].used) {
                memBlocks[i - 1].size += memBlocks[i].size;
                memBlocks.erase(memBlocks.begin() + i);
                i--;
                cout << "合并前一个空闲分区，新分区大小：" << memBlocks[i].size << "KB\n";
            }
            if (i < memBlocks.size() - 1 && !memBlocks[i + 1].used) {
                memBlocks[i].size += memBlocks[i + 1].size;
                memBlocks.erase(memBlocks.begin() + i + 1);
                cout << "合并后一个空闲分区，新分区大小：" << memBlocks[i].size << "KB\n";
            }
            break;
        }
    }
    cout << "进程 " << targetPCB.name << " 撤销成功！\n";
}

// 显示主菜单
void showMenu() {
    cout << "\n==================== 进程管理模拟系统 ====================\n";
    cout << "1. 创建进程\n";
    cout << "2. 显示所有进程PCB信息\n";
    cout << "3. 显示内存分配状态（文字+图形化）\n";
    cout << "4. 撤销进程（按优先级从高到低）\n";
    cout << "0. 退出系统\n";
    cout << "==========================================================\n";
    cout << "请选择操作（0-4）：";
}

int main() {
    setConsoleUTF8();        // 设置控制台编码
    initMemory(1024);        // 初始化1024KB内存
    int choice;

    while (true) {
        showMenu();
        cin >> choice;
        switch (choice) {
            case 1: createProcess(); break;   // 创建进程
            case 2: showPCB(); break;         // 显示PCB
            case 3: showMemory(); break;      // 显示内存状态
            case 4: destroyProcess(); break;  // 撤销进程
            case 0: 
                cout << "\n感谢使用，退出系统！\n";
                return 0;
            default: 
                cout << "\n无效操作！请输入0-4之间的数字。\n";
        }
    }
}
