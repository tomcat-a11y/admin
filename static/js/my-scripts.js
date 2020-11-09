
/*
显示警告
d: 警告的div的dom节点
t: 显示时间，单位毫秒
h: 显示的文字内容
callback: 警告消失后要执行的函数
 */
function alertMsg(d, t, h, callback) {
    d.innerHTML = h;
    d.hidden = false;
    setTimeout(()=>{
        d.hidden = true;
        if(typeof callback == "function"){
            callback();
        }
    }, t);
}

/*
时间戳转换时间
needTime: 时间戳
 */
function formatDate(needTime) {
    function add0(m){return m<10?'0'+m:m }
    //needTime是整数，否则要parseInt转换
    let time = new Date(needTime);
    let y = time.getFullYear();
    let m = time.getMonth()+1;
    let d = time.getDate();
    let h = time.getHours();
    let mm = time.getMinutes();
    let s = time.getSeconds();
    return y+'-'+add0(m)+'-'+add0(d)+' '+add0(h)+':'+add0(mm)+':'+add0(s);
}