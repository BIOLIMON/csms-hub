// SPDX-FileCopyrightText: 2026 Nicolás Müller, PGR Lab (Universidad Andrés Bello)
// SPDX-License-Identifier: CERN-OHL-S-2.0
// =====================================================================
//  Caja CSMS Hub (perfboard 70x90)  -  mismo estilo y tornilleria que la caja Fenocam
//  M3 DIN912 roscando directo en el plastico, sin tuercas ni insertos.
//  Coordenadas: (0,0) = esquina inferior izquierda de la placa vista desde arriba,
//  z=0 = cara superior de la placa.  Pared "atras" = Y max (USB y jack).
//  Piezas: "base"  "tapa" (sale boca abajo)  "contraplaca"
//  Vistas: "montaje"  "abierta"   Pruebas: "choque_*" (deben salir vacias)
// =====================================================================
include <placa.scad>     // generado por gen_placa.py desde el layout de KiCad
parte = "montaje";
marcas = true;           // logos y textos (false = exporta mas rapido)
separar_marcas = false;  // true = sin marcas rellenas, para 3MF de dos colores
$fn = 48;

/* ---------------- tornillos (de Fenocam) ---------------- */
m3_piloto = 2.7;  m3_paso = 3.4;  m3_cabeza = 5.5;
tornillo_tapa = 10;  tornillo_oled = 8;
/* ---------------- OLED (medida en Fenocam) -------------- */
oled_x = 25;  oled_y = 27;  oled_t = 1.2;  oled_vidrio = 4 - 1.2;
disp_x = 25;  disp_y = 13.45;  disp_desde = 5;  vent_m = 0.7;
oled_holg = 1.0;         // holgura total del alojamiento
borde_ag = 2.0;  oled_avell = 2.5;  contra_t = 4;
oled_c = [-3.8, 38];     // centro en la tapa; pines hacia +Y
/* ---------------- caja ---------------- */
pared = 2.4;  piso = 2.4;  tapa_t = 3;  tapa_cb = 1.5;
labio_h = 3;  labio_t = 1.6;  ajuste = 0.25;
r_ext = 6;  chaflan = 1.2;  capa = 0.3;  boss_r = 4.5;  boss_off = 3.2;
bahia = 23;              // izquierda: jack y cables
derecha = 8.5;           // derecha: cables de sensores
holg_y = 0.6;  bajo = 5;  alto = 33;  pcb = 1.6;
/* ---------------- aberturas ---------------- */
jack_d = 11.4;  jack_x = -8;  jack_z = 18;     // jack GC3-8, montaje 11 mm
usb = [14, 10];  usb_x = 54.05;  usb_z = 13.6;
sens = [57.2, 7.5, 14.8, 44.5];                // hueco sensores x, y, ancho, largo
faldon = 8;                                    // el faldon baja hasta 8 mm de la placa
hex = 3;  paso = 4.4;
/* ---------------- marcas ---------------- */
grabado = 0.6;  engrosar = 0.15;  icono_alto = 30;  wordmark_ancho = 74;
fuente = "Liberation Sans:style=Bold";
$relleno = false;

/* ---------------- derivados ---------------- */
xi0 = -bahia;  xi1 = 70 + derecha;  yi0 = -holg_y;  yi1 = 90 + holg_y;
ox0 = xi0 - pared;  oy0 = yi0 - pared;  out_x = xi1 - xi0 + 2*pared;  out_y = yi1 - yi0 + 2*pared;
zp = -pcb - bajo;  zt = alto;  zf = zp - piso;
r_in = r_ext - pared;
o_rx = oled_x + oled_holg;  o_ry = oled_y + oled_holg;
pad_h = oled_t + oled_vidrio + 0.2;  pad_x = o_rx + 6;  pad_y = o_ry + 6;
o_hx = oled_x/2 - borde_ag;  o_hy = oled_y/2 - borde_ag;
prof_tapa = tornillo_tapa - (tapa_t - tapa_cb) + 0.8;
bp = [for(x=[ox0+pared-boss_off, ox0+out_x-pared+boss_off], y=[oy0+pared-boss_off, oy0+out_y-pared+boss_off]) [x,y]];

/* ---------------- 2D ---------------- */
module rrect(x,y,r) offset(r) offset(-r) square([x,y]);
module rc(x,y,r) translate([-x/2,-y/2]) rrect(x,y,r);
module huella() {
  translate([ox0,oy0]) rrect(out_x,out_y,r_ext);
  for(p=bp) hull() { translate(p) circle(boss_r);
    b=r_ext+2; translate([p[0]<0?ox0:ox0+out_x-b, p[1]<45?oy0:oy0+out_y-b]) square(b); }
}
module cav(d=0) offset(delta=-d) translate([xi0,yi0]) rrect(xi1-xi0,yi1-yi0,r_in);
module extruir_chaflan(h) {
  n=ceil(chaflan/capa);
  for(k=[0:n-1]) translate([0,0,k*capa]) linear_extrude(capa+.01) offset(delta=-chaflan+k*capa) children();
  translate([0,0,n*capa-.01]) linear_extrude(h-n*capa+.01) children();
}
module panal(x0,x1,y0,y1) { dz=paso*.866;
  for(r=[0:floor((y1-y0)/dz)]) for(x=[x0+(r%2)*paso/2:paso:x1]) translate([x,y0+r*dz]) circle(d=hex,$fn=6); }
module glider(c,g) { p=c+g; for(q=[[1,2],[2,1],[0,0],[1,0],[2,0]]) translate([q[0]*p-1.5*c-g,q[1]*p-1.5*c-g]) square(c); }
module icono(h) offset(r=engrosar) resize([0,h],auto=true) import("logos/phyto_icon_mono.svg",center=true);
module wordmark(w) offset(r=engrosar) resize([w,0],auto=true) import("logos/phyto_wordmark_mono.svg",center=true);
module atras(h=pared+2) translate([0,yi1+h-1,0]) rotate([90,0,0]) linear_extrude(h) children();  // 2D: x=X, y=Z

/* ---------------- BASE ---------------- */
module base() {
  difference() {
    translate([0,0,zf]) extruir_chaflan(zt-zf) huella();
    translate([0,0,zp]) linear_extrude(100) cav();
    for(p=bp) translate([p[0],p[1],zt-prof_tapa]) cylinder(d=m3_piloto,h=prof_tapa+1);
    atras() translate([jack_x,jack_z]) circle(d=jack_d);
    atras() translate([usb_x,usb_z]) rc(usb[0],usb[1],3);
    atras() panal(11,36,8,27);                                     // junto al disipador
    panal_izq();                                                   // entrada de aire
    for(x=[xi0+6,xi1-6],y=[yi0+6,yi1-6]) translate([x,y,zf-.01]) cylinder(d=10.4,h=.8);
    if(marcas) base_marcas();
  }
  // apoyos de la placa con tope lateral
  for(y=[0,41,84]) { l=(y==41?8:6);
    translate([-2.4,y,zp-.1]) cube([6,l,bajo+.1]);
    translate([-2.4,y,zp-.1]) cube([2,l,bajo+pcb+1.3]);
    translate([66.4,y,zp-.1]) cube([6,l,bajo+.1]);
    translate([70.4,y,zp-.1]) cube([2,l,bajo+pcb+1.3]); }
}
module panal_izq() for(r=[0:4],i=[0:12]) translate([ox0-1, 18+i*paso+(r%2)*paso/2, -2+r*paso*.866]) rotate([0,90,0]) cylinder(d=hex,h=pared+2,$fn=6);
module base_marcas() {
  e = $relleno?0:1;
  translate([(xi0+xi1)/2, oy0-e, (zf+zt)/2]) rotate([90,0,0]) translate([0,0,-grabado-e]) linear_extrude(grabado+e) wordmark(wordmark_ancho);
  translate([(xi0+xi1)/2, 45, zf-e]) linear_extrude(grabado+e) mirror([1,0,0]) { glider(5,1.2); translate([0,-18]) text("CSMS HUB v1",size=5,font=fuente,halign="center"); }
}

/* ---------------- TAPA ---------------- */
module oled_cortes() {
  difference() {
    translate([-o_rx/2,-o_ry/2,-pad_h-1]) cube([o_rx,o_ry,pad_h+1]);
    for(sx=[-1,1],sy=[-1,1]) intersection() {
      translate([sx*o_hx,sy*o_hy,-pad_h+oled_t]) cylinder(d=6.5,h=pad_h);
      lim = sy>0?4.3:5.5;
      translate([-o_rx/2, sy>0?o_ry/2-lim:-o_ry/2, -pad_h]) cube([o_rx,lim,pad_h+1]); }
  }
  translate([-6.5,o_ry/2-1,-pad_h-1]) cube([13,pad_y,pad_h+1-.01]);      // cables
  translate([-8,-o_ry/2-1.5,-pad_h-1]) cube([16,3,oled_t+2.5]);          // flex
  translate([0,oled_y/2-disp_desde-disp_y/2,0]) hull() { w=disp_x-2*vent_m; h=disp_y-2*vent_m;
    translate([0,0,-.01]) cube([w,h,.02],center=true); translate([0,0,tapa_t+.01]) cube([w+2*tapa_t,h,.02],center=true); }
  for(sx=[-1,1],sy=[-1,1]) translate([sx*o_hx,sy*o_hy,0]) {
    translate([0,0,-pad_h-1]) cylinder(d=m3_paso,h=pad_h+tapa_t+2);
    translate([0,0,tapa_t-oled_avell]) cylinder(d=m3_cabeza+.5,h=oled_avell+1); }
}
module en_oled() translate([oled_c[0],oled_c[1],zt]) children();
module tapa() {
  difference() {
    union() {
      translate([0,0,zt+tapa_t]) mirror([0,0,1]) extruir_chaflan(tapa_t) huella();
      translate([0,0,zt-labio_h]) linear_extrude(labio_h+.01) difference() { cav(ajuste); cav(ajuste+labio_t); }
      en_oled() translate([0,0,-pad_h]) linear_extrude(pad_h+.01) rc(pad_x,pad_y,2);
      // pilares que sujetan las esquinas de la placa
      for(x=[2.6,67.4],y=[2.6,87.4]) translate([x,y,.3]) cylinder(d=5.6,h=zt-.2);
      // faldon del hueco (3 lados)
      difference() {
        translate([0,0,faldon]) linear_extrude(zt-faldon+.1) translate([sens[0]-1.6,sens[1]-1.6]) rrect(19,sens[3]+3.2,2.5);
        translate([0,0,faldon-1]) linear_extrude(zt) translate([sens[0],sens[1]]) square([40,sens[3]]);
      }
    }
    for(p=bp) translate([p[0],p[1],zt]) { translate([0,0,-1]) cylinder(d=m3_paso,h=tapa_t+2);
      translate([0,0,tapa_t-tapa_cb]) cylinder(d=m3_cabeza+.5,h=tapa_cb+1); }
    en_oled() oled_cortes();
    // hueco de sensores, con borde biselado
    translate([0,0,zt-1]) linear_extrude(tapa_t+2) translate([sens[0],sens[1]]) rrect(sens[2],sens[3],2);
    hull() { translate([0,0,zt+tapa_t-1]) linear_extrude(.01) translate([sens[0],sens[1]]) rrect(sens[2],sens[3],2);
             translate([0,0,zt+tapa_t+.01]) linear_extrude(.01) translate([sens[0]-1,sens[1]-1]) rrect(sens[2]+2,sens[3]+2,3); }
    // ranuras para amarracables
    for(i=[0:3]) translate([74.2,sens[1]+3+i*11.2,zt-1]) cube([1.9,4.6,tapa_t+2]);
    // ventilacion sobre los reguladores
    translate([0,0,zt-1]) linear_extrude(tapa_t+2) panal(12,44,66,80);
    if(marcas) tapa_marcas();
  }
}
module tapa_marcas() translate([0,0,zt+tapa_t-grabado]) linear_extrude(grabado+($relleno?0:1)) {
  translate([28.5,34]) icono(icono_alto);
  translate([jack_x,83]) text("9V DC",size=4,font=fuente,halign="center");
  translate([usb_x,83]) text("USB",size=4,font=fuente,halign="center");
  translate([sens[0]+sens[2]/2,sens[1]+sens[3]+4]) text("SENSORES",size=3.2,font=fuente,halign="center");
  for(s=[1,4,8,12,16]) translate([0,90-(8.17+(12+s)*2.54)]) {
    translate([sens[0]-5.6,0]) text(str(s),size=3,font=fuente,halign="right",valign="center");
    translate([sens[0]-4.8,-.35]) square([2.8,.7]); }
}

/* ---------------- CONTRAPLACA OLED ---------------- */
module contraplaca() difference() {
  union() {
    linear_extrude(contra_t) difference() { rc(pad_x,pad_y,2); square([o_rx,o_ry],center=true); }
    for(sx=[-1,1],sy=[-1,1]) intersection() {
      translate([sx*o_hx,sy*o_hy,0]) cylinder(d=6,h=contra_t);
      translate([sx>0?o_rx/2-4.2:-o_rx/2-5, sy>0?o_ry/2-4:-o_ry/2-5, -1]) cube([9.2,9,contra_t+2]); }
  }
  for(sx=[-1,1],sy=[-1,1]) translate([sx*o_hx,sy*o_hy,-1]) cylinder(d=m3_piloto,h=contra_t+2);
}
module contra_puesta() en_oled() translate([0,0,-pad_h]) mirror([0,0,1]) contraplaca();

/* ---------------- piezas compradas ---------------- */
module extras() {
  color("#164a8a") en_oled() translate([0,0,-pad_h]) difference() { translate([-oled_x/2,-oled_y/2,0]) cube([oled_x,oled_y,oled_t-.05]);
     for(sx=[-1,1],sy=[-1,1]) translate([sx*o_hx,sy*o_hy,-1]) cylinder(d=3,h=4); }
  color("#111") en_oled() translate([-disp_x/2,oled_y/2-disp_desde-disp_y,-pad_h+oled_t]) cube([disp_x,disp_y,oled_vidrio]);
  jack();
}
module jack() {
  color("#ccc") translate([jack_x,yi1+pared,jack_z]) rotate([90,0,0]) { translate([0,0,-2]) cylinder(d=14,h=1.99); cylinder(d=10.9,h=18); translate([0,0,pared+.05]) cylinder(d=15,h=2.4,$fn=6); cylinder(d=8,h=28); }
}
module todo() { translate([0,0,.05]) placa_poblada(); extras(); }

if(parte=="base") base();
else if(parte=="tapa") translate([0,0,zt+tapa_t]) rotate([180,0,0]) tapa();
else if(parte=="contraplaca") contraplaca();
else if(parte=="base_color") base_marcas($relleno=true);
else if(parte=="tapa_color") translate([0,0,zt+tapa_t]) rotate([180,0,0]) tapa_marcas($relleno=true);
else if(parte=="choque_base") intersection(){ base(); todo(); }
else if(parte=="choque_tapa") intersection(){ tapa(); todo(); }
else if(parte=="choque_contra") intersection(){ translate([0,0,-.05]) contra_puesta(); union(){ todo(); base(); tapa(); } }
else if(parte=="choque_extras") intersection(){ placa_poblada(); extras(); }
else if(parte=="choque_base_tapa") intersection(){ base(); translate([0,0,.05]) tapa(); }
else if(parte=="abierta") { color("#dfe3e6") base(); placa_poblada(); translate([0,0,48]) { extras_oled(); color("#f2f2ee") tapa(); } color("#e8912d") translate([0,0,38]) contra_puesta(); translate([0,0,0]) jack(); }
else if(parte=="interior") { color("#dfe3e6") base(); placa_poblada(); extras(); }
else if(parte=="tapa_dentro") { color("#f2f2ee") tapa(); color("#e8912d") translate([0,0,-12]) contra_puesta(); }
else { color("#cfd6da") base(); color("#f2f2ee") tapa(); placa_poblada(); extras(); }
module extras_oled() intersection(){ extras(); translate([-60,0,0]) cube([100,80,100]); }
echo(str("Exterior: ",out_x," x ",out_y," x ",zt-zf+tapa_t," mm (mas orejas de tornillos)"));
echo(str("Rosca OLED en contraplaca: ",tornillo_oled-(tapa_t-oled_avell)-pad_h," de ",contra_t));
