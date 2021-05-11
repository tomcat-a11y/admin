function getCookie(cname) {
  var name = cname + "=";
  var ca = document.cookie.split(';');
  for(var i=0; i<ca.length; i++)
  {
    var c = ca[i].trim();
    if (c.indexOf(name)==0) return c.substring(name.length,c.length);
  }
  return "";
}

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

function formatSecond(needSecond) {
    let need_hour = parseInt(needSecond / (60 * 60));
    let need_minute = parseInt((needSecond - need_hour * 60 *60) / 60);
    let need_second = parseInt(needSecond - need_hour * 60 * 60 - need_minute * 60);
    let result = need_second + "秒";
    if(need_hour > 0){
        result = need_hour + "时" + need_minute + "分" + result;
    } else if (need_minute > 0){
        result = need_minute + "分" + result;
    }
    return result
}

/*
取get参数，
variable: 参数的key
 */
function getQueryVariable(variable){
   var query = window.location.search.substring(1);
   var vars = query.split("&");
   for (var i=0;i<vars.length;i++) {
           var pair = vars[i].split("=");
           if(pair[0] == variable){return pair[1];}
   }
   return false;
}

/*
货币缩写转符号
currency_type： 货币类型的缩写
 */
function currencySymbol(currency_type) {
    if(currency_type.length === 0)
        return "";
    else{
        symbol = {
            'cny': "￥",
            'usd': "$",
        }
        currency_symbol = symbol[currency_type.toString().toLowerCase()]
        if(typeof(currency_symbol) == "undefined"){
            return "";
        } else {
            return currency_symbol;
        }
    }
}



function copyToClip(content, message) {
    var aux = document.createElement("input");
    aux.setAttribute("value", content);
    document.body.appendChild(aux);
    aux.select();
    document.execCommand("copy");
    document.body.removeChild(aux);
    if (message == null) {
        alert("复制成功");
    } else {
        alert(message);
    }
}

function formatTraffic(b) {
    // let m = parseInt(b / 1024);
    // b = b % 1024;
    // let g = parseInt(m / 1024);
    // m = m % 1024
    // return  (g ? g + "GB " : "") + (m ? m + "MB " : "") + b + "B"
    let g =  b / 1024 / 1024 / 1024;
    if(g > 1){
        return g.toFixed(2) + "GB"
    }
    let m =  b / 1024 / 1024;
    if(m > 1){
        return m.toFixed(2) + "MB"
    }
    let k = b / 1024;
    if(k > 1){
        return k.toFixed(2) + "KB"
    }
    return b + "B"
}