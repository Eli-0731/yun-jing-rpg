# view.sh Shots|List|ListShots [表名]：合併場景定點拍照／列物件，照片排成 view/<表名>.jpg
G="D:/chengtian/1-進行中/unity63-main/apps/game"; V="D:/chengtian/4-素材與快取/a2-plan/unity/view"; cd "$G"; "/c/Program Files/Unity/Hub/Editor/6000.3.28f1/Editor/Unity.exe" -batchmode -projectPath "$G" -executeMethod YunJing.Editor.${3:-A12View}.$1 -quit -logFile "$V/view.log"; echo VIEW $?; grep -a "error CS\|Exception\|Shader error\|^A12" "$V/view.log" | sort -u | cut -c1-240 | head
[ -n "$2" ] && python - "$V" "$2" <<'PY'
import sys; from PIL import Image,ImageDraw
V,n=sys.argv[1:]; L=[l.split()[0] for l in open(V+'/cams.txt') if l.strip() and l[0]!='#']; W,H=960,540; o=Image.new('RGB',(W*2,H*((len(L)+1)//2)))
for i,k in enumerate(L): m=Image.open(f'{V}/out/{k}.png').resize((W,H),3); ImageDraw.Draw(m).text((8,8),k,fill=(255,40,40)); o.paste(m,(i%2*W,i//2*H))
o.save(f'{V}/{n}.jpg',quality=90)
PY
