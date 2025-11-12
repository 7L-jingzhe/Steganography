import cv2
import struct


def encode_data_to_image():
    # 以二进制模式读取input.txt文件内容
    try:
        with open("input.txt", "rb") as file:
            binary_data = file.read()
    except FileNotFoundError:
        print("错误：找不到input.txt文件")
        return
    except Exception as e:
        print(f"读取文件时发生错误：{e}")
        return

    # 获取文件后缀名（默认为txt）
    file_extension = "txt"

    # 计算数据大小（以位为单位）
    data_size_bits = len(binary_data) * 8

    # 将二进制数据按位储存为列表
    data_list = []
    for byte in binary_data:
        # 将每个字节转换为8位二进制字符串
        binary_byte = format(byte, "08b")
        # 将每个位添加到数据列表
        for bit in binary_byte:
            data_list.append(int(bit))

    # 构建头部信息：
    # 1. 第一个字节存储文件后缀名的长度
    # 2. 接下来m个字节存储文件后缀名的ASCII码
    # 3. 接下来4个字节存储数据大小（以位为单位）

    # 文件后缀名
    extension_bytes = file_extension.encode("ascii")
    extension_length = len(extension_bytes)

    # 数据大小（32位无符号整数）
    data_size_bytes = struct.pack(">I", data_size_bits)  # 大端序，4字节

    # 构建头部信息的位列表
    header_list = []

    # 添加文件后缀名长度（1字节）
    header_list.extend([int(bit) for bit in format(extension_length, "08b")])

    # 添加文件后缀名
    for byte in extension_bytes:
        header_list.extend([int(bit) for bit in format(byte, "08b")])

    # 添加数据大小（4字节）
    for byte in data_size_bytes:
        header_list.extend([int(bit) for bit in format(byte, "08b")])

    # 将头部信息和数据合并
    full_data_list = header_list + data_list

    print(f"成功读取数据，共 {len(full_data_list)} 位二进制数据")
    print(f"文件后缀名: {file_extension}")
    print(f"数据大小: {data_size_bits} 位")

    # 用opencv读取input.png数据
    try:
        img = cv2.imread("input.png", cv2.IMREAD_UNCHANGED)
        if img is None:
            print("错误：无法读取input.png文件")
            return
    except Exception as e:
        print(f"读取图片时发生错误：{e}")
        return

    # 检查图片格式，确保有透明度通道
    if img.shape[2] < 4:
        print("警告：输入图片没有透明度通道，将创建带透明度通道的图片")
        # 如果图片没有透明度通道，转换为RGBA格式
        img = cv2.cvtColor(img, cv2.COLOR_BGR2BGRA)

    height, width, channels = img.shape
    print(f"图片尺寸：{width}x{height}, 通道数：{channels}")

    # 定义指针，记录数据列表上的读取位置
    pointer = 0

    # 计算图片最大可容纳的数据量
    max_capacity = height * width * 4  # 每个像素有4个通道
    if len(full_data_list) > max_capacity:
        print(f"错误：数据量({len(full_data_list)}位)超过图片容量({max_capacity}位)")
        print("无法编码所有数据")
        return

    # 按每个像素的r、g、b和透明度通道的顺序遍历图片的每个像素
    for y in range(height):
        for x in range(width):
            # 获取当前像素的BGR和透明度值
            # OpenCV的通道顺序是B,G,R,A
            b, g, r, a = img[y, x]

            # 处理蓝色通道
            if pointer < len(full_data_list):
                bit = full_data_list[pointer]
                if bit == 0:
                    b = b & 0b11111110  # 二进制最后一位置0
                else:
                    b = b | 0b00000001  # 二进制最后一位置1
                pointer += 1

            # 处理绿色通道
            if pointer < len(full_data_list):
                bit = full_data_list[pointer]
                if bit == 0:
                    g = g & 0b11111110
                else:
                    g = g | 0b00000001
                pointer += 1

            # 处理红色通道
            if pointer < len(full_data_list):
                bit = full_data_list[pointer]
                if bit == 0:
                    r = r & 0b11111110
                else:
                    r = r | 0b00000001
                pointer += 1

            # 处理透明度通道
            if pointer < len(full_data_list):
                bit = full_data_list[pointer]
                if bit == 0:
                    a = a & 0b11111110
                else:
                    a = a | 0b00000001
                pointer += 1

            # 更新像素值
            img[y, x] = [b, g, r, a]

            # 如果数据已经全部编码完成，提前退出循环
            if pointer >= len(full_data_list):
                break
        if pointer >= len(full_data_list):
            break

    # 将新的图片数据写入output.png文件
    try:
        success = cv2.imwrite("output.png", img)
        if success:
            print("成功编码数据到output.png")
            print(f"共编码了 {pointer} 位二进制数据")
            print(
                f"数据利用率：{pointer}/{max_capacity} ({pointer / max_capacity * 100:.2f}%)"
            )
        else:
            print("错误：保存图片失败")
    except Exception as e:
        print(f"保存图片时发生错误：{e}")


if __name__ == "__main__":
    # 执行编码
    encode_data_to_image()
