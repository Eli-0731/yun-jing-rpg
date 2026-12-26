# weir.sh <表名>：重算石壩 → 放進 Unity → 定點拍照
Q="D:/chengtian/4-素材與快取/a2-plan"; cd "D:/chengtian/4-素材與快取/a1-scene"; python bl.py "$Q/weir/w.log" -b --factory-startup -P "$Q/weir/weir.py" >/dev/null; grep -a "Error\|stones\|DONE\|flow\|line [0-9]*, in" "$Q/weir/w.log"; bash "$Q/unity/view.sh" Try "$1" A12Weir | grep -v memorysetup
python -c "
from PIL import Image
o=Image.new('RGB',(1600,1800)); o.paste(Image.open('$Q/unity/view/out/${2:-front}.png'),(0,0)); o.paste(Image.open('$Q/unity/view/out/${3:-gate}.png'),(0,900)); o.save('$Q/unity/view/z.jpg',quality=90)"
