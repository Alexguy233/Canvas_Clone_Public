function say_hi(elt) {
    console.log("Welcome to", elt.innerText);
}

function make_table_sortable(table){
    let sortButtons = table.querySelectorAll("th.sort-column");
    for(let sortButton of sortButtons){  
        //Get a list of body rows
        //for each add an element attribute
        let rowsOrigin = table.querySelector("tbody").querySelectorAll("tr");
        let i = 0;
        for(let rowOrigin of rowsOrigin){
            rowOrigin.setAttribute("data-index", i.toString());
            i = i + 1;
        }
        table.querySelector("tbody").innerHTML = "";
        table.querySelector("tbody").append(...Array.from(rowsOrigin));

        //START UNSORTED, CLICK, SORT ASCENDING, CLICK, SORT DESCENDING, CLICK, Sort UNSORTED
        //get all table rows, row
        sortButton.addEventListener("click", (e) => {
            let indexCell = sortButton.cellIndex;  
            let sortStatus = null;
            sortStatus = Array.from(sortButton.classList).find(className => className === "sort-asc" || className === "sort-desc");
            if(typeof sortStatus === "undefined"){
                let body = table.querySelector("tbody");
                let rows = Array.from(body.querySelectorAll("tr"));
                //rows.sort((a, b) => ascSortFun(a, b));
                rows = sortFun(rows, indexCell, true);
                body.innerHTML = "";
                body.append(...rows);

                sortButton.classList.add("sort-asc");
            }
            else if(sortStatus === "sort-desc") {
                let body = table.querySelector("tbody");
                let rows = Array.from(body.querySelectorAll("tr"));
                rows.sort((a, b) => unSortFun(a, b));
                body.innerHTML = "";
                body.append(...rows);

                sortButton.classList.remove("sort-desc");
            }
            else if(sortStatus === "sort-asc"){
                let body = table.querySelector("tbody");
                let rows = Array.from(body.querySelectorAll("tr"));
                rows = sortFun(rows, indexCell, false);
                body.innerHTML = "";
                body.append(...rows);

                sortButton.classList.replace("sort-asc", "sort-desc");
            }
        });
    }
}

//each <tr> has <tds>
function sortFun(rows, indexCell, toAsc){
    rows.sort((a,b)=>{
    let data1 = a.cells[indexCell].getAttribute("data-value");
    let data2 = b.cells[indexCell].getAttribute("data-value");
    let num1 = parseFloat(data1);
    let num2 = parseFloat(data2);
    if(toAsc)
        return (num1-num2).toFixed(3);
    else
        return(num2-num1).toFixed(3);
    });
    return rows;
}

function unSortFun(row1, row2){
    return parseInt(row1.getAttribute("data-index")) - parseInt(row2.getAttribute("data-index"));
}

function make_form_async(formElement){
    let child = document.createElement("p");
    formElement.appendChild(child);
    formElement.addEventListener("submit", async (e) => {
        const csrfToken = document.querySelector('[name=csrfmiddlewaretoken]').value;
        e.preventDefault();
        let formData = new FormData(formElement);
        try{
            let response = await fetch(formElement.action, {method: "POST", body: formData, headers: { 'X-CSRFToken': csrfToken}});
            if(!response.ok)
                throw new Error("BAD RESPONSE FROM Fetch");
            child.textContent="Upload Succeeded";
        }
        catch (e){
            child.textContent=e.message;

        }
        
    });

}

function make_grade_hypothesized(tableElement){
    let hypoButton = document.createElement("button");
    hypoButton.textContent = "Hypothesize";
    let parentDiv = tableElement.parentNode;
    parentDiv.insertBefore(hypoButton, tableElement);

    hypoButton.addEventListener("click", (e) => {
        //let hypoStatus = Array.from(tableElement.classList).find(className => className === "hypothesized");
        if(!tableElement.classList.contains("hypothesized")){
            tableElement.classList.add("hypothesized");
            hypoButton.textContent = "Actual grades";

            let body = tableElement.querySelector("tbody");
            let rows = Array.from(body.querySelectorAll("tr"));
            for(let row of rows){
                let tableData = row.querySelector("td:last-child");
                if (tableData.innerText==="Not Due" || tableData.innerText==="Ungraded"){
                    let originalVal = tableData.innerText;
                    tableData.innerHTML = '<input type="number" min="0" data-original="">';
                    tableData.dataset.original=originalVal;
                    row.classList.add("editable-grade");
                    tableData.addEventListener("keyup", (e) => {generateGrade(tableElement)});
                }
            }
            body.innerHTML = "";
            body.append(...rows);

        }
        else{
            tableElement.classList.remove("hypothesized");
            hypoButton.textContent = "Hypothesize";

            let body = tableElement.querySelector("tbody");
            let rows = Array.from(body.querySelectorAll("tr"));
            for(let row of rows){
                let tableData = row.querySelector("td:last-child");
                if (row.classList.contains("editable-grade")){
                    let originalVal = tableData.getAttribute("data-original");
                    tableData.innerHTML = originalVal;
                    row.classList.remove("editable-grade");
                }
            }
            body.innerHTML = "";
            body.append(...rows);
        }
        generateGrade(tableElement);

    });
}

function generateGrade(tableElement){
    let totalScore = 0;
    let totalEarnedPoints = 0;
    let totalPossiblePoints = 0;
    let body = tableElement.querySelector("tbody");
    let rows = Array.from(body.querySelectorAll("tr"));
    for(let row of rows){
        let tableData = row.querySelector("td:last-child");
        let input = tableData.querySelector('input[type="number"]');
        if(input && !isNaN(parseFloat(input.value))){
            let currentPossiblePoints = parseFloat(tableData.getAttribute("data-weight"));
            totalPossiblePoints += currentPossiblePoints;
            totalEarnedPoints += parseFloat(tableData.querySelector('input[type="number"]').value)/100.0*currentPossiblePoints;
        }
        else if(!isNaN(parseFloat(tableData.textContent))){
            let currentPossiblePoints = parseFloat(tableData.getAttribute("data-weight"));
            totalPossiblePoints += currentPossiblePoints;
            totalEarnedPoints += parseFloat(tableData.innerText)/100.0*currentPossiblePoints;
        }
        else if(tableData.innerText === "Ungraded"){

        }
        else if(tableData.innerText === "Not Due"){

        }
        else if(tableData.innerText === "Missing"){
            totalEarnedPoints += 0;
            totalPossiblePoints += parseFloat(tableData.getAttribute("data-weight"));
        }
    }
    if (totalPossiblePoints <= 0.00000000001){
        totalScore = 100+"%";
    }
    else {
        totalScore = (totalEarnedPoints/totalPossiblePoints*100).toFixed(2)+"%";
    }
    console.log("totalEarned = " + totalEarnedPoints);
    console.log("totalPossible = " + totalPossiblePoints);
    console.log("totalScore = " + totalScore);
    let finalGradeElement = tableElement.querySelector("tfoot").querySelector("tr:last-child").querySelector("td:last-child");
    finalGradeElement.innerText=totalScore
}


say_hi(document.querySelector("h1"));

//Should this be onload?
//if(document.querySelector("h1")=="Your grades"){
 //   document.getElementById("tableProfile").className = "unsorted"; //returns one
//}

//EFFECTIVE MAIN FUNTION
document.addEventListener('DOMContentLoaded', function() {
    let sortableTables = document.getElementsByClassName("sortable"); //returns all
    for(let table of sortableTables){
        make_table_sortable(table)
    }
    let asynchForms = document.getElementsByClassName("asynch-form");
    for(let asynchForm of asynchForms){
        make_form_async(asynchForm);
    }
    let hypoTables = document.getElementsByClassName("hypotable");
    for(let table of hypoTables){
        make_grade_hypothesized(table);
    }
});

/*
<script>
//make the right column (score) of table be 
// able to switch direction if it is clicked 
// (bigger scores earlier or bigger scores later)

//Write a function called 
//make_table_sortable(table)
//it takes in one argument and modifies
//it to re-sort if clicked

// Add a click handler to the header cell
// use an eventListener to do so
//Table can have 3 states. unsorted, sorted 
//ascending, or sorted descending. 

//This all goes in main.js
</script> */

//Pull the class name from the item element.class_name
// name will be sortascedn, sort descend, etc,
//Initialize the table when page is loaded here
//