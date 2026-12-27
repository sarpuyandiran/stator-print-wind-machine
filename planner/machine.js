/* THE MACHINE. The only file to change when the real machine is built or measured.
   All values are design values, not measured. Units: mm, mm/s, degrees C, N. */
(function(root){
const machine={bed:[300,300],tower:[106,150],maxX:282,maxTurnRadius:102,headRadius:35,toolZ:155, // maxX: no printing further to the right. toolZ: needle tip height for going around the wire guide
  travelZ:105, // tip height of the nozzles and the scoop when they go sideways: higher up they would hit the wire guide
  reach:41, // from the turning axis of the needle head to the needle tip. Measure it on the real head
  beam:62,guideZ:320,around:90, // at tool height the needle head goes around the wire guide on a circle of this radius
  // wire: pull at the needle tip (4 to 6 is good, 3 is too little), and the largest pull the slipping tensioner lets through (N)
  wire:{pull:5,peak:8},
  needleBody:{half:6,gap:4,length:22,drop:25},
  // scoop: one fixed part for every stator. Three fingers move in and out together, like a lathe chuck, and hold the top edge
  scoop:{min:36,max:102,ledge:4,pad:8,width:10,thick:8,clear:45,body:60,open:5,force:15},
  iron:{name:'iron',temp:195,flow:3,speed:40,density:1.85},plain:{name:'plain',temp:210,flow:8,speed:70,density:1.24},
  layer:.2,line:.62,bedTemp:60,
  // after printing. release: the stator comes loose from its sheet at about this temperature, and the bed is held just below it, never cold.
  // wind: as soon as the stator is on the tower the bed warms up again and stays there until the last turn, so the foot of the tower keeps its grip
  releaseTemp:38,windTemp:50,zSpeed:60,xySpeed:150};
// PrusaSlicer settings that belong to the parts, not to the machine
// tower: the four walls carry the load, the fill only keeps the top closed. first: speed of the first layer
machine.prusa={nozzle:.6,stator:{perimeters:3,fill:'100%'},tower:{perimeters:4,fill:'20%',brim:5,first:25}};
if(typeof module!=='undefined'&&module.exports)module.exports=machine;else root.WINDER_MACHINE=machine;
})(typeof window!=='undefined'?window:globalThis);
