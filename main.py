freq=59 #30分钟发一次邮件汇报
limit=1050007880#最大300条数据，停止，发送邮件汇报
mailflag=True
latest_price=0
yyeaRr=2024
receive_list=['782568799@qq.com', ]#'3196446357@qq.com'] #,'2397462028@qq.com']
import time,random
import requests,os,datetime
import pandas as pd
import smtplib
import warnings
import os
import matplotlib.pyplot as plt
from urllib.request import urlopen
from bs4 import BeautifulSoup as bs
from email.header import Header
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.image import MIMEImage
start=time.monotonic()
TEST_SECONDS = int(os.environ.get('AUGUSTPOUNDS_TEST_SECONDS', '0'))
if TEST_SECONDS and not 1 <= TEST_SECONDS <= 600:
    raise ValueError('Invalid smoke test duration')
AUDIT_PATH = os.environ.get('AUGUSTPOUNDS_AUDIT_PATH')
if TEST_SECONDS and not AUDIT_PATH:
    raise ValueError('Smoke test requires independent audit path')


def beijing_time():
    """Human-readable China Standard Time; never modifies CSV timestamps."""
    return datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8))).strftime('%Y-%m-%d %H:%M:%S (UTC+8)')
warnings.filterwarnings('ignore')




url=r'https://www.boc.cn/sourcedb/whpj/'


###############################
df = pd.read_csv(r'Formal Art/send.csv', encoding='utf16')
if df.empty or not {'发布日期', '现汇卖出价'}.issubset(df.columns):
    raise RuntimeError('Missing or invalid historical CSV')
df['发布日期'] = pd.to_datetime(df['发布日期'], errors='raise', format='mixed')
if df['发布日期'].isna().any():
    raise RuntimeError('Missing historical timestamp')
df = df.drop_duplicates(['发布日期']).sort_values('发布日期')
latest_price = float(df.iloc[-1]['现汇卖出价'])
price = latest_price

def persist_history(frame):
    output = frame.drop_duplicates(['发布日期']).sort_values('发布日期')
    output.to_csv('SEND.csv.tmp', index=False, encoding='utf16')
    os.replace('SEND.csv.tmp', 'SEND.csv')

#################################

from smtplib import SMTP_SSL
from email.header import Header
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.application import MIMEApplication
from email.mime.image import MIMEImage
import time


def sendmail(receive_mail,title=None,sendtime=None):
    global mailflag
    if TEST_SECONDS:
        mailflag = False
        return
    send_usr = '782568799@qq.com'  # 发件人
    send_pwd = os.environ.get('SMTP_PASSWORD', '')
    if not send_pwd:
        print('SMTP_PASSWORD not configured; email skipped', flush=True)
        mailflag = False
        return
    receive = receive_mail#'782568799@qq.com'  # 接收者
    content = '发送于{}<p><a href="{}">GBPCNY-中国银行现价动态</a></p>'.format(beijing_time(),url)
    #content 内容设置
    html_img = f'<p>{content}<br><img src="cid:image1"></br></p>' # html格式添加图片
    email_server = 'smtp.qq.com'


    msg = MIMEMultipart() # 构建主体
    msg['Subject'] = Header(title,'utf8')  # 邮件主题
    msg['From'] = "ForeX_Git <782568799@qq.com>" #send_usr  # 发件人
    msg['To'] = Header('midy','utf8') # 收件人--这里是昵称
    
    # msg.attach(MIMEText(content,'html','utf-8'))  # 构建邮件正文,不能多次构造
    attchment = MIMEApplication(open(r'data_boc\{}.png'.format("SEND"),'rb').read()) # 文件
    attchment.add_header('Content-Disposition','attachment',filename=r'data_boc\{}.png'.format("SEND"))
    msg.attach(attchment)  # 添加附件到邮件
    attchment2 = MIMEApplication(open(r'{}.csv'.format('SEND'),'rb').read()) # 文件
    attchment2.add_header('Content-Disposition','attachment',filename=r'{}.csv'.format('SEND'))
    msg.attach(attchment2)  # 添加附件到邮件
    
    f = open(r'data_boc\{}.png'.format("SEND"), 'rb')  #打开图片
    msgimage = MIMEImage(f.read())
    f.close()
    msgimage.add_header('Content-ID', '<image1>')  # 设置图片
    msg.attach(msgimage)
    msg.attach(MIMEText(html_img,'html','utf-8'))  # 添加到邮件正文
    try:
        smtp = SMTP_SSL(email_server, timeout=20)  #指定邮箱服务器
        smtp.ehlo(email_server)   # 部分邮箱需要
        smtp.login(send_usr,send_pwd)  # 登录邮箱
        smtp.sendmail(send_usr,receive,msg.as_string())  # 分别是发件人、收件人、格式
        smtp.quit()  # 结束服务
        print(receive_mail,'邮件发送成功,mailflag已经改成False!',beijing_time())
        mailflag=False
    except Exception as E:
        print('发送失败',E)
        return 'sent'
    
    
    
count=0
timelist=[]

now_cn = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8)))
if now_cn.weekday() >= 5:
    raise RuntimeError('Weekend in Beijing: collection stopped')
weekend_cn = (now_cn + datetime.timedelta(days=5-now_cn.weekday())).replace(hour=0, minute=0, second=0, microsecond=0)
start = time.monotonic()
deadline = start + min(TEST_SECONDS or 19800, (weekend_cn-now_cn).total_seconds())
persist_history(df)
print('Collection deadline:', (now_cn + datetime.timedelta(seconds=deadline-start)).isoformat(), flush=True)
while time.monotonic() < deadline:
    count+=1
    try:
        time.sleep(4)
        r = urlopen(url, timeout=15)
        c = r.read()
        bs_obj = bs(c,"html")
        t = bs_obj.find_all("table")[1]
        all_tr = t.find_all("tr")
        all_tr.pop(0) 
        for r in all_tr:
            all_td = r.find_all("td")
            if all_td[0].text.strip() == "英镑":
                price=float(all_td[3].text)
                
                print(price,end='.')
                timestamp = pd.Timestamp(all_td[-2].text.strip())
                if pd.isna(timestamp):
                    raise ValueError('Empty bank timestamp')
                if AUDIT_PATH:
                    import csv
                    import uuid
                    exists = os.path.exists(AUDIT_PATH)
                    with open(AUDIT_PATH, 'a', encoding='utf-8', newline='') as audit:
                        writer = csv.writer(audit)
                        if not exists:
                            writer.writerow(['observation_id', 'run_id', 'observed_at_utc', 'bank_timestamp', 'price'])
                        writer.writerow([str(uuid.uuid4()), os.environ.get('GITHUB_RUN_ID', 'local'), datetime.datetime.now(datetime.timezone.utc).isoformat(), timestamp.isoformat(), price])
                    print('OBSERVATION', timestamp.isoformat(), price, flush=True)
                if timestamp not in df['发布日期'].values:
                    record = dict(zip([i.text for i in t.find_all('th')], [i.text for i in all_td]))
                    record['发布日期'] = timestamp
                    df = pd.concat([df, pd.DataFrame([record])], ignore_index=True)
                    persist_history(df)
                    
#                 print( all_td[-2].text ,'len=',len(df),end='\t')               

#         print(time.ctime()[14:16],end='分.')
        
    except Exception as E:
        print(134,E, flush=True)
        continue
    
    df = df.assign(**{'现汇卖出价': pd.to_numeric(df['现汇卖出价'], errors='raise')})
    df=df.drop_duplicates(['发布日期'])
    df['发布日期']=pd.to_datetime(df['发布日期'], errors='raise', format='mixed')
    df1=df.sort_values(by=['发布日期'],ascending=[True])#按值，降序排列

    df1=df.set_index(['发布日期'])
    df1.index=pd.to_datetime(df1.index)
    
    #######################插入新增功能：涨价提醒###################
    def rise_warning(df):
        plt.close()
        print("\n\n插入功能：程序继续，发送邮件记录。")
        df = df.assign(**{'现汇卖出价': pd.to_numeric(df['现汇卖出价'], errors='raise')})
        pd.to_numeric(df1['现汇卖出价']).plot()
        plt.scatter(df1[df1['现汇卖出价']==df1['现汇卖出价'].min()]['现汇卖出价'].index[0],
                    pd.to_numeric(df1[df1['现汇卖出价']==df1['现汇卖出价'].min()]['现汇卖出价'].values[0]),
                   color='r',marker='p')
        print(df1[df1['现汇卖出价']==df1['现汇卖出价'].min()]['现汇卖出价'].index[0], '(UTC+8)', pd.to_numeric(df1[df1['现汇卖出价']==df1['现汇卖出价'].min()]['现汇卖出价'].values[0]))
        plt.xticks(rotation=30)
#         plt.text(df1[df1['现汇卖出价']==df1['现汇卖出价'].min()]['现汇卖出价'].index[0],
#                     pd.to_numeric(df1[df1['现汇卖出价']==df1['现汇卖出价'].min()]['现汇卖出价'].values[0])*.99985, 
#                  '{}lowest{}'.format(pd.to_numeric(df1[df1['现汇卖出价']==df1['现汇卖出价'].min()]['现汇卖出价'].values[0]),df1[df1['现汇卖出价']==df1['现汇卖出价'].min()]['现汇卖出价'].index[0]), ha='center')
        plt.grid()
    
        plt.xlabel("China Time (UTC+8)")
        plt.title( '{}Lowest{} (UTC+8)'.format(pd.to_numeric(df1[df1['现汇卖出价']==df1['现汇卖出价'].min()]['现汇卖出价'].values[0]),df1[df1['现汇卖出价']==df1['现汇卖出价'].min()]['现汇卖出价'].index[0]))
        sendtime=beijing_time().replace(":","_")
        plt.savefig(r'data_boc\{}.png'.format("SEND")) 
           
        persist_history(df)
        try:
            for receive_mail in receive_list:
                sendmail(receive_mail,"《GBP rised_{}》".format(price)+beijing_time(),sendtime=sendtime)
        except Exception as E:
            print(152,E)
       #######################################################
    if TEST_SECONDS:
        latest_price = price
        continue
    if   price>latest_price:
        latest_price=price
        rise_warning(df)
    elif price<latest_price:
        latest_price=price
    # elif price==latest_price:
    #     continue;
    # # continue;
        

    if int(time.ctime()[14:16])%freq==1 and not mailflag:mailflag=True
    if int(time.ctime()[14:16])%freq==0 and mailflag:
        plt.close()
        print("\n\nfreq达到，程序继续，发送邮件记录。")
        df = df.assign(**{'现汇卖出价': pd.to_numeric(df['现汇卖出价'], errors='raise')})

        pd.to_numeric(df1['现汇卖出价']).plot()
        plt.scatter(df1[df1['现汇卖出价']==df1['现汇卖出价'].min()]['现汇卖出价'].index[0],
                    pd.to_numeric(df1[df1['现汇卖出价']==df1['现汇卖出价'].min()]['现汇卖出价'].values[0]),
                   color='r',marker='p')
        print(df1[df1['现汇卖出价']==df1['现汇卖出价'].min()]['现汇卖出价'].index[0], '(UTC+8)', pd.to_numeric(df1[df1['现汇卖出价']==df1['现汇卖出价'].min()]['现汇卖出价'].values[0]))
        plt.xticks(rotation=30)
#         plt.text(df1[df1['现汇卖出价']==df1['现汇卖出价'].min()]['现汇卖出价'].index[0],
#                     pd.to_numeric(df1[df1['现汇卖出价']==df1['现汇卖出价'].min()]['现汇卖出价'].values[0])*.99985, 
#                  '{}lowest{}'.format(pd.to_numeric(df1[df1['现汇卖出价']==df1['现汇卖出价'].min()]['现汇卖出价'].values[0]),df1[df1['现汇卖出价']==df1['现汇卖出价'].min()]['现汇卖出价'].index[0]), ha='center')
        plt.grid()
        plt.xlabel("发布日期 (UTC+8)")
        plt.title( '{}Lowest{} (UTC+8)'.format(pd.to_numeric(df1[df1['现汇卖出价']==df1['现汇卖出价'].min()]['现汇卖出价'].values[0]),df1[df1['现汇卖出价']==df1['现汇卖出价'].min()]['现汇卖出价'].index[0]))
        sendtime=beijing_time().replace(":","_")
        plt.savefig(r'data_boc\{}.png'.format("SEND"))  
        
        persist_history(df)
        try:
            for receive_mail in receive_list:
                sendmail(receive_mail,"《Github中行{}min日志_{}》".format(freq,price)+beijing_time())
        except Exception as E:
            print(188,E)
        continue;  
        
    elif len(df)>limit:
        print("\n\nlimit超限，程序停止。发送邮件。")
        df = df.assign(**{'现汇卖出价': pd.to_numeric(df['现汇卖出价'], errors='raise')})
        df=df.drop_duplicates(['发布日期'])
        df['发布日期']=pd.to_datetime(df['发布日期'], errors='raise', format='mixed')
        df1=df.sort_values(by=['发布日期'],ascending=[True])#按值，降序排列
        
        df1=df.set_index(['发布日期'])
        df1.index=pd.to_datetime(df1.index)
        pd.to_numeric(df1['现汇卖出价']).plot()
        plt.scatter(df1[df1['现汇卖出价']==df1['现汇卖出价'].min()]['现汇卖出价'].index[0],
                    pd.to_numeric(df1[df1['现汇卖出价']==df1['现汇卖出价'].min()]['现汇卖出价'].values[0]),
                   color='r',marker='p')
        print(df1[df1['现汇卖出价']==df1['现汇卖出价'].min()]['现汇卖出价'].index[0], '(UTC+8)', pd.to_numeric(df1[df1['现汇卖出价']==df1['现汇卖出价'].min()]['现汇卖出价'].values[0]))
        plt.xticks(rotation=30)
#         plt.text(df1[df1['现汇卖出价']==df1['现汇卖出价'].min()]['现汇卖出价'].index[0],
#                     pd.to_numeric(df1[df1['现汇卖出价']==df1['现汇卖出价'].min()]['现汇卖出价'].values[0])*.99985, 
#                  '{}最低点{}'.format(pd.to_numeric(df1[df1['现汇卖出价']==df1['现汇卖出价'].min()]['现汇卖出价'].values[0]),df1[df1['现汇卖出价']==df1['现汇卖出价'].min()]['现汇卖出价'].index[0]), ha='center')
        plt.grid()
        plt.xlabel("发布日期 (UTC+8)")
        plt.title( '{}Lowest{} (UTC+8)'.format(pd.to_numeric(df1[df1['现汇卖出价']==df1['现汇卖出价'].min()]['现汇卖出价'].values[0]),df1[df1['现汇卖出价']==df1['现汇卖出价'].min()]['现汇卖出价'].index[0]))
        sendtime=beijing_time().replace(":","_")
        plt.savefig(r'data_boc\{}.png'.format("SEND"))    
        
        persist_history(df)
        try:
            for receive_mail in receive_list:
                sendmail(receive_mail,"《Github中行{}min日志_{}》".format(freq,price)+beijing_time())
        except:pass;
        
        break;
    else:continue;

persist_history(df)
print('Final history saved:', len(df), 'rows', flush=True)
try:
    sendmail(receive_list[0], "《终止提醒》")
except Exception as exc:
    print('Final email could not be sent:', exc, flush=True)
print("Collection finished (up to 19800 seconds).", flush=True)
