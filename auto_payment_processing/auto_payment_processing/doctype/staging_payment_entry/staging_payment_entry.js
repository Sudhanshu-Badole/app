// Copyright (c) 2024, Agkiya and contributors
// For license information, please see license.txt

// frappe.ui.form.on("Staging Payment Entry", {
// 	refresh(frm) {

// 	},
// });
frappe.ui.form.on('Staging Payment Entry', {
    refresh: function(frm) {
        // Add event listener for checkbox change
        frm.fields_dict.checkbox_field.df.onchange = function() {
            enableAddButton(frm);
        };

        // Add event listener for Add button click
        frm.add_custom_button(__('Add'), function() {
            addFieldToNextChild(frm);
        }).addClass('btn-primary').attr('id', 'addButton').prop('disabled', true);
    }
});

function enableAddButton(frm) {
    var checkboxValue = frm.doc.checkbox_field;

    // Get the Add button and Child 2 fields
    var addButton = $('#addButton');
    var child2Fields = ['field1', 'field2'];  // Add your fieldnames here

    if (checkboxValue) {
        addButton.prop('disabled', false);
        frm.toggle_display('child2_section', true);

        // Enable validation for required fields in Child 2
        for (var i = 0; i < child2Fields.length; i++) {
            frm.set_df_property(child2Fields[i], 'reqd', true);
        }
    } else {
        addButton.prop('disabled', true);
        frm.toggle_display('child2_section', false);

        // Disable validation for required fields in Child 2
        for (var i = 0; i < child2Fields.length; i++) {
            frm.set_df_property(child2Fields[i], 'reqd', false);
        }
    }
}

function addFieldToNextChild(frm) {
    var child1Checkbox = frm.doc.checkbox_field;
    var child2Fields = ['field1', 'field2'];  // Add your fieldnames here

    if (child1Checkbox) {
        var child2Section = frm.add_child('child2_section', {
            'doctype': 'Your Child Doctype'  // Add your child doctype here
        });

        // Copy values from Child 2 fields to the new child
        for (var i = 0; i < child2Fields.length; i++) {
            child2Section[child2Fields[i]] = frm.doc[child2Fields[i]];
        }

        // Refresh the form to show the newly added child
        frm.refresh_field('child2_section');
    }
}
