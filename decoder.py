import decoder_lite as dcl
import os


def get_image_files(image_folder="output/image"):
    """
    获取output/image文件夹中的图片文件列表
    """
    image_files = []

    # 确保image文件夹存在
    if not os.path.exists(image_folder):
        print(f"错误：{image_folder}文件夹不存在")
        return []

    # 获取所有图片文件
    for file in os.listdir(image_folder):
        file_path = os.path.join(image_folder, file)
        if os.path.isfile(file_path) and file.lower().endswith(
            (".png", ".jpg", ".jpeg")
        ):
            image_files.append(file)

    if not image_files:
        print("错误：input/image文件夹中没有找到图片文件")
        return []

    return image_files


def parse_segment_info(segment_file_name):
    """
    解析分段文件名，提取原文件名、段号和总段数
    格式：原文件名/段号/总段数
    """
    try:
        parts = segment_file_name.split("/")
        if len(parts) == 3:
            original_name = parts[0]
            segment_num = int(parts[1])
            total_segments = int(parts[2])
            return original_name, segment_num, total_segments
        else:
            print(f"错误：分段文件名格式不正确: {segment_file_name}")
            return None, None, None
    except Exception as e:
        print(f"解析分段文件名时发生错误: {e}")
        return None, None, None


def reconstruct_file(data_dict, output_path):
    """
    将数据按不同文件进行拼接
    """
    # 遍历datadict中的数据
    for file_name, segments in data_dict.items():
        # 检查是否所有段都已收集
        total_segments = len(segments)
        expected_segments = max(segments.keys()) + 1 if segments else 0

        if total_segments != expected_segments:
            print(
                f"警告：文件 {file_name} 可能缺少部分段，期望 {expected_segments} 段，实际 {total_segments} 段"
            )

        # 按段号排序
        sorted_segments = sorted(segments.items(), key=lambda x: x[0])

        # 拼接所有段的数据
        all_data_bits = []
        for segment_num, data_bits in sorted_segments:
            all_data_bits.extend(data_bits)

        # 将位列表转换为字节
        original_data = dcl.bits_to_bytes(all_data_bits)

        # 确保输出目录存在
        # os.makedirs("output", exist_ok=True)
        if not os.path.exists(output_path):
            os.makedirs(output_path)
            print(f"目录 '{output_path}' 已创建")

        # 保存解码后的数据
        success = dcl.save_decoded_data(original_data, f"output/{file_name}")

        if not success:
            print(f"保存解码数据失败: {file_name}")


def decoder(image_folder="output/image", output_path="output"):
    """
    主函数
    """
    image_files = get_image_files(image_folder)
    if not image_files:
        return

    # 创建字典来存储不同文件的数据段
    # 结构: {文件名: {段号: 数据位列表}}
    data_dict = {}

    for image in image_files:
        file_name, data_bits = dcl.decoder(image_path=f"{image_folder}/{image}")

        if file_name is None:
            print(f"跳过文件 {image}，可能不是分段文件")
            continue

        # 解析分段信息
        original_name, segment_num, total_segments = parse_segment_info(file_name)

        if original_name is None:
            print(f"无法解析分段信息: {file_name}")
            continue

        print(f"处理文件: {original_name}, 段 {segment_num + 1}/{total_segments}")
        print("-" * 10)

        # 初始化文件字典（如果不存在）
        if original_name not in data_dict:
            data_dict[original_name] = {}

        # 存储段数据
        data_dict[original_name][segment_num] = data_bits

    # 将数据按不同文件进行拼接
    reconstruct_file(data_dict, output_path)


if __name__ == "__main__":
    decoder(image_folder="output/image", output_path="output")
