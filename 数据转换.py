import numpy as np
import matplotlib.pyplot as plt
import pandas as pd
data = pd.read_excel(r"C:\Users\fanfan\Desktop\R.xlsx")
plt.rcParams['axes.unicode_minus'] = False
plt.rcParams['font.sans-serif'] = ['SimHei']
bc = data.iloc[:,0].values.T
fs = data.iloc[:,121].values


def yy(fs):
    dx =  np.mean(np.diff(bc))
    R = np.array(fs)
    fd = np.gradient(R,dx)
    dd = np.gradient(fd,dx)
    ds = 1 / R
    log = np.log10(R)
    dlog = np.gradient(log,dx )
    ddlog = np.gradient(dlog,dx )
    log1r = np.log10(1/R)
    dds = np.gradient(1/R,dx )
    ddds = np.gradient(dds,dx )
    sqr = np.sqrt(R)
    dsqr = np.gradient(sqr,dx )
    ddsqr = np.gradient(dsqr,dx )
    dlog1r = np.gradient(log1r, dx)
    ddlog1r = np.gradient(dlog1r,dx )
    window_size = 50
    sm = np.convolve(fs, np.ones(window_size) / window_size, mode='same')
    sms = fs - sm
    return R,fd,dd,ds,log,dlog,ddlog,log1r,dds,ddds,sqr,dsqr,ddsqr,dlog1r,ddlog1r,sms


y = ["R","一阶导","二阶导","倒数","对数","对数一阶导","对数二阶导","对倒数","倒数一阶导","倒数二阶导","平方根","平方根一阶导","平方根二阶导","对倒数一阶导","对倒数二阶导","去包络线处理"]
x = yy(fs)



if "__main__" == __name__:
 for z in range(1,17):
     plt.subplot(4,4,z)
     plt.title(str(y[z-1]))
     plt.plot(bc, x[z-1],lw = 0.5)
     print("关于R的",y[z-1],"绘图完成")
 plt.tight_layout()
 plt.show()














