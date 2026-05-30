// function openLogin(){

// document.getElementById(
// "loginModal"
// ).style.display="flex";

// }



function openLogin(){

document
.getElementById(
"loginModal"
)

.style.display=
"flex";

}

function closeLogin(){

document
.getElementById(
"loginModal"
)

.style.display=
"none";

}


function showLogin(role){

document
.getElementById(
"loginForm"
)

.style.display=
"block";


document
.getElementById(
"loginTitle"
)

.innerHTML=

role + " Login";

}


window.onclick=
function(e){

let modal=

document
.getElementById(
"loginModal"
);

if(
e.target==
modal
){

modal.style.display=
"none";

}

}