const fs=require('fs')
fs.mkdirSync("static",{recursive:true})
fs.copyFileSync('app.js','static/app.js')
for(const [src,dest] of [['alpinejs/dist/cdn.min.js','alpine.js'],['chart.js/dist/chart.umd.js','chart.js']]){
 fs.copyFileSync('node_modules/'+src,'static/'+dest)
}
